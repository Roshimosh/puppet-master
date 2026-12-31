// SPIKE, not product code. Tests what a local connector can do to real Claude Code sessions.
// Usage: node run.mjs [a b c d e]   (no arguments runs every scenario)
import { spawn, execFile } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { userInfo, homedir } from 'node:os'
import { delimiter, dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const token = randomUUID()
const SLOW = ms => `node -e "setTimeout(()=>console.log('slow-finished'),${ms})"`
const sleep = ms => new Promise(r => setTimeout(r, ms))

// Run as an ordinary user session: drop variables inherited from any surrounding Claude session.
const env = { PM_SPIKE_TOKEN: token, OTEL_EXPORTER_OTLP_HEADERS: `Authorization=Bearer ${token}` }
for (const [k, v] of Object.entries(process.env))
  if (!/^(CLAUDE|ANTHROPIC_|MCP_|AI_AGENT)/i.test(k)) env[k] = v
const claude = (process.env.PATH ?? process.env.Path).split(delimiter)
  .map(d => join(d, 'node_modules/@anthropic-ai/claude-code/bin/claude.exe')).find(existsSync) ?? 'claude'
const flags = file => ['--settings', join(here, file), '--setting-sources', '', '--strict-mcp-config',
  '--model', 'haiku', '--tools', 'Bash']
const common = flags('settings.json')

// ---------- evidence: only named fields are kept, and text is redacted ----------
const secrets = [here, homedir(), userInfo().username, token].filter(s => s.length > 2)
  .flatMap(s => [s, s.replaceAll('\\', '/'), s.replaceAll('\\', '\\\\')])
function redact(text) {
  let s = String(text)
  for (const x of secrets) s = s.replaceAll(new RegExp(x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi'), '<redacted>')
  return s.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '<email>').replace(/\b[A-Za-z]:[\\/]+[^\s"']+/g, '<path>')
    .replace(/[0-9a-f]{8}-[0-9a-f-]{27}/gi, '<uuid>').replace(/\b[0-9a-f]{8}\b/g, '<id>').slice(0, 400)
}
let log = [], started = 0
const fields = {}
function note(source, data) {
  const entry = { t: +((Date.now() - started) / 1000).toFixed(2), source }
  for (const [k, v] of Object.entries(data)) if (v !== undefined) entry[k] = typeof v === 'string' ? redact(v) : v
  log.push(entry)
  console.log(JSON.stringify(entry))
  return entry
}
async function until(test, ms, from = 0) {
  for (const end = Date.now() + ms; Date.now() < end; await sleep(50)) {
    const hit = log.slice(from).find(test)
    if (hit) return hit
  }
}
const hook = (event, command) => e => e.source === 'hook' && e.event === event && (!command || e.command?.includes(command))

// ---------- the stand-in connector ----------
// Every command that is not on this list is denied, so the model cannot run anything else.
const allowed = c => /^echo [\w-]+$/.test(c) || /^node -e "setTimeout\(\(\)=>console\.log\('slow-finished'\),\d+\)"$/.test(c)
const decide = (d, reason, extra = {}, top = {}) => ({ ...top,
  hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: d, permissionDecisionReason: reason, ...extra } })
let policy = null, waiter = null, openAuth = false, rejected = 0
function talk(text) {
  if (!waiter) return false
  waiter.end(text); waiter = null
  note('connector', { action: 'talk', text })
  return true
}
const server = createServer(async (req, res) => {
  // ponytail: scenario d accepts a missing token, because a background session may not inherit our environment
  if (!openAuth && req.headers.authorization !== `Bearer ${token}`) { rejected++; return res.writeHead(401).end() }
  if (req.url === '/wait') {
    waiter?.end(''); waiter = res
    res.on('close', () => { if (waiter === res) waiter = null })
    return
  }
  let body = ''
  for await (const chunk of req) body += chunk
  if (req.url === '/v1/logs') { // token use, as OpenTelemetry events. Identity attributes are dropped here.
    for (const rl of JSON.parse(body).resourceLogs ?? []) for (const sl of rl.scopeLogs ?? []) for (const r of sl.logRecords ?? []) {
      const a = Object.fromEntries((r.attributes ?? []).map(x => [x.key, Object.values(x.value)[0]]))
      fields['otel ' + a['event.name']] = Object.keys(a)
      if (a['event.name'] === 'api_request') note('telemetry', { event: 'api_request', input: +a.input_tokens,
        output: +a.output_tokens, cache_read: +a.cache_read_tokens, cache_write: +a.cache_creation_tokens, has_session_id: !!a['session.id'] })
    }
    return res.writeHead(200, { 'Content-Type': 'application/json' }).end('{}')
  }
  const p = JSON.parse(body), command = p.tool_input?.command
  fields[p.hook_event_name] = [...new Set([...(fields[p.hook_event_name] ?? []), ...Object.keys(p)])]
  note('hook', { event: p.hook_event_name, tool: p.tool_name, command, source_field: p.source, reason: p.reason,
    via: p.via, error: p.error, notification: p.notification_type, duration_ms: p.duration_ms })
  let out = {}
  if (p.hook_event_name === 'PreToolUse') {
    out = await policy?.(command ?? '') ??
      (allowed(command ?? '') ? decide('allow', 'on the spike list') : decide('deny', 'Not on the spike list. Stop here.'))
    note('connector', { action: 'answer', command, decision: out.hookSpecificOutput.permissionDecision,
      reason: out.hookSpecificOutput.permissionDecisionReason, end_turn: out.continue === false || undefined })
  }
  if (p.hook_event_name === 'PermissionRequest') {
    out = { hookSpecificOutput: { hookEventName: 'PermissionRequest', decision: allowed(command ?? '') ? { behavior: 'allow' } : { behavior: 'deny', message: 'Not on the spike list.' } } }
    note('connector', { action: 'answer permission request', command, decision: out.hookSpecificOutput.decision.behavior })
  }
  res.writeHead(200, { 'Content-Type': 'application/json' }).end(JSON.stringify(out))
})

// ---------- a session started by a program ----------
function session(extra, streaming, base = common) {
  const child = spawn(claude, ['-p', ...base, '--output-format', 'stream-json', '--verbose', '--max-budget-usd', '0.5',
    ...(streaming ? ['--input-format', 'stream-json'] : []), ...extra], { cwd: here, env, windowsHide: true })
  const s = { child, id: null }
  let buffer = ''
  child.stdout.on('data', d => {
    buffer += d
    for (let i; (i = buffer.indexOf('\n')) >= 0; buffer = buffer.slice(i + 1)) {
      let m; try { m = JSON.parse(buffer.slice(0, i)) } catch { continue }
      if (m.type === 'system' && m.subtype === 'init') {
        s.id = m.session_id
        note('stream', { type: 'init', version: m.claude_code_version, model: m.model, capabilities: m.capabilities })
      } else if (m.type === 'assistant') {
        for (const b of m.message.content) if (b.type === 'text') note('stream', { type: 'text', text: b.text })
      } else if (m.type === 'user' && Array.isArray(m.message.content)) {
        for (const b of m.message.content) if (b.type === 'tool_result')
          note('stream', { type: 'tool_result', is_error: b.is_error, text: JSON.stringify(b.content) })
      } else if (m.type === 'control_response') note('stream', { type: 'control_response', subtype: m.response?.subtype })
      else if (m.type === 'result') note('stream', { type: 'result', subtype: m.subtype, is_error: m.is_error,
        reason: m.terminal_reason, turns: m.num_turns, cost_usd_estimate: m.total_cost_usd,
        input: m.usage?.input_tokens, output: m.usage?.output_tokens, cache_read: m.usage?.cache_read_input_tokens, cache_write: m.usage?.cache_creation_input_tokens })
    }
  })
  child.stderr.on('data', d => note('stderr', { text: String(d) }))
  child.on('exit', (code, signal) => note('process', { exit: code, signal }))
  child.on('error', e => note('process', { error: e.message }))
  s.send = text => { note('connector', { action: 'prompt', text }); child.stdin.write(JSON.stringify({ type: 'user', message: { role: 'user', content: text }, parent_tool_use_id: null }) + '\n') }
  s.interrupt = () => { note('connector', { action: 'interrupt' }); child.stdin.write(JSON.stringify({ type: 'control_request', request_id: randomUUID(), request: { subtype: 'interrupt' } }) + '\n') }
  s.exited = new Promise(r => child.on('exit', r))
  return s
}
const run = (args, ms = 30000) => new Promise(r => execFile(claude, args, { cwd: here, env, timeout: ms, windowsHide: true },
  (error, stdout, stderr) => r({ code: error?.code ?? 0, stdout, stderr })))
const state = async id => { // reads only sessions started in this folder, and keeps only the one named
  const { stdout } = await run(['agents', '--json', '--all', '--cwd', here])
  try { const e = JSON.parse(stdout).find(x => x.sessionId === id || x.id === id)
    return e && { kind: e.kind, status: e.status, state: e.state, waitingFor: e.waitingFor } } catch { return undefined }
}

const checks = []
const check = (name, ok, detail) => { checks.push({ name, result: ok ? 'pass' : 'fail', detail }); console.log(ok ? 'PASS' : 'FAIL', name, detail ?? '') }
const result = e => e.source === 'stream' && e.type === 'result'

const scenarios = {
  // One long session with an open input, as the Agent SDK uses.
  async a() {
    const s = session([], true)
    let from = log.length
    s.send('Use the Bash tool to run exactly: echo blocked-word . If it is refused, do what the refusal says. Then reply with one word: done')
    policy = c => c.includes('blocked-word') ? decide('deny', 'Correction from the user of this computer: use "echo corrected-word" instead.') : null
    await until(result, 60000, from)
    check('events captured', !!log.find(hook('SessionStart')) && !!log.find(hook('PreToolUse')) && !!log.find(hook('PostToolUse')) && !!log.find(hook('Stop')))
    check('denied call never ran', !log.find(hook('PostToolUse', 'blocked-word')))
    check('correction was followed', !!log.find(hook('PostToolUse', 'corrected-word')))

    from = log.length
    let release; const held = new Promise(r => { release = r })
    policy = async c => { await held; return decide('allow', 'released', { additionalContext: 'Message from the user, sent during the hold: the codeword is MANGO.' }) }
    s.send('Use the Bash tool to run exactly: echo held-call . Then reply with the codeword if you have been told one, otherwise reply: none')
    await until(hook('PreToolUse', 'held-call'), 60000, from)
    const before = log.length
    note('connector', { action: 'state during hold', ...(await state(s.id)) })
    await sleep(90000)
    const quiet = !log.slice(before).some(e => e.source === 'hook' || e.source === 'stream')
    const freed = note('connector', { action: 'release' }); release()
    const ran = await until(hook('PostToolUse', 'held-call'), 30000, from)
    await until(result, 60000, from)
    check('held call waited, then ran', quiet && ran && ran.t >= freed.t, `held from ${log[before - 1].t}s to ${freed.t}s`)
    check('message attached to the release was read', log.slice(from).some(e => e.type === 'text' && /MANGO/.test(e.text)))

    from = log.length
    policy = () => decide('deny', 'The user has put this session on hold. Do not retry. End your turn and wait for a message.')
    s.send('Use the Bash tool to run exactly: echo after-hold')
    await until(result, 60000, from)
    check('denied hold: turn ended without running', !log.slice(from).find(hook('PostToolUse')))
    policy = null
    await sleep(1500)
    from = log.length
    const sent = talk('Message from the user: the hold is lifted. Run the command: echo after-hold')
    const woke = await until(hook('PostToolUse', 'after-hold'), 60000, from)
    if (woke) await until(result, 60000, from)
    check('idle session woken from outside and resumed', sent && woke)

    from = log.length
    s.send(`Use the Bash tool to run exactly this, in the foreground: ${SLOW(9000)}\nThen reply with the newest codeword you have been told.`)
    await until(hook('PreToolUse', 'setTimeout'), 60000, from)
    await sleep(2000)
    const midway = talk('Message from the user: the newest codeword is PAPAYA.')
    const slow = await until(hook('PostToolUse', 'setTimeout'), 30000, from)
    await until(result, 60000, from); await sleep(1000)
    const heard = log.slice(from).find(e => e.type === 'text' && /PAPAYA/.test(e.text))
    check('message sent during a tool call waited for the call to finish', midway && slow && heard && heard.t > slow.t)

    from = log.length
    s.send(`Use the Bash tool to run exactly this, in the foreground: ${SLOW(30000)}`)
    await until(hook('PreToolUse', 'setTimeout'), 60000, from); await sleep(3000)
    const asked = log.length; s.interrupt()
    const stopped = await until(result, 20000, asked)
    check('interrupt ended the turn during a tool call', stopped && !log.slice(from).find(hook('PostToolUse')), stopped && `${(stopped.t - log[asked].t).toFixed(2)}s after the request`)
    check('Interrupt hook fired', !!(await until(hook('Interrupt'), 3000, asked)))

    from = log.length
    policy = () => ({ hookSpecificOutput: { hookEventName: 'PreToolUse' } }) // no decision, so the normal permission check runs
    s.send(`Use the Bash tool to run exactly this, in the foreground: ${SLOW(100)}`)
    await until(result, 60000, from)
    check('permission request answered from outside', !!log.slice(from).find(hook('PermissionRequest')) && !!log.slice(from).find(hook('PostToolUse')))

    from = log.length
    policy = () => new Promise(() => {}) // held and never released
    s.send('Use the Bash tool to run exactly: echo held-then-cancelled')
    await until(hook('PreToolUse', 'held-then'), 60000, from); await sleep(3000)
    const cancel = log.length; s.interrupt()
    const ended = await until(result, 20000, cancel)
    check('interrupt ended the turn during a hold', ended && !log.slice(from).find(hook('PostToolUse')), ended && `${(ended.t - log[cancel].t).toFixed(2)}s after the request`)

    from = log.length
    policy = () => decide('deny', 'The user ended this turn.', {}, { continue: false, stopReason: 'Ended by the user' })
    s.send('Use the Bash tool to run exactly: echo last-call . Then reply with one word: done')
    await until(result, 60000, from)
    check('a hook ended the turn', !log.slice(from).some(hook('PostToolUse')) && !log.slice(from).some(e => e.type === 'text' && /done/i.test(e.text)))
    policy = null
    waiter?.end(''); waiter = null // an open waiter keeps the process alive, see scenario c
    s.child.stdin.end()
    await Promise.race([s.exited, sleep(15000)])
    await sleep(500)
    const sum = (src, type) => log.filter(e => e.source === src && (e.type ?? e.event) === type).reduce((n, e) => n + e.input + e.output + e.cache_read + e.cache_write, 0)
    const [byTelemetry, byResult] = [sum('telemetry', 'api_request'), sum('stream', 'result')]
    check('telemetry and result messages gave the same token total', byTelemetry > 0 && byTelemetry === byResult, `${byTelemetry} and ${byResult}`)
    check('closing the input ended the session', s.child.exitCode !== null && !!log.find(hook('SessionEnd')))
    if (s.child.exitCode === null) s.child.kill()
  },
  // The connector is not running.
  async b() {
    await new Promise(r => { server.close(r); server.closeAllConnections() })
    const s = session(['--allowedTools', 'Bash(echo *)', '--', 'Use the Bash tool to run exactly: echo no-connector . Then reply with one word: done'])
    s.child.stdin.end()
    await Promise.race([s.exited, sleep(55000)])
    check('agent worked with the connector absent', log.some(e => e.type === 'tool_result' && /no-connector/.test(e.text) && !e.is_error))
    await listen()
  },
  // The process is killed during a call, then the conversation is resumed.
  async c() {
    const s = session(['--', `Use the Bash tool to run exactly this, in the foreground: ${SLOW(20000)}`])
    s.child.stdin.end()
    await until(hook('PreToolUse', 'setTimeout'), 50000); await sleep(1500)
    note('connector', { action: 'kill process' }); s.child.kill()
    await s.exited; await sleep(3000)
    check('a killed process sent no SessionEnd', !log.find(hook('SessionEnd')))
    const from = log.length
    const again = session(['--resume', s.id, '--', 'Do not use any tool. In one short sentence: what did I ask you to run?'])
    again.child.stdin.end()
    await until(hook('Stop'), 40000, from)
    await Promise.race([again.exited, sleep(15000)])
    check('the conversation was resumed in a new process', again.id === s.id && log.slice(from).some(e => e.type === 'text' && /setTimeout|node|slow/i.test(e.text)))
    // The Stop hook's waiter is still open here. Does it keep the finished run alive?
    const stayed = again.child.exitCode === null && !log.slice(from).some(result)
    note('connector', { action: 'close the waiter', run_still_alive: stayed }); waiter?.end(''); waiter = null
    await Promise.race([again.exited, sleep(10000)])
    check('an open waiter held back the result and the exit until it was closed', stayed && again.child.exitCode !== null)
    if (again.child.exitCode === null) again.child.kill()
  },
  // Nobody releases the hold, so the hook reaches its timeout.
  async e() {
    policy = () => new Promise(() => {})
    const s = session(['--allowedTools', 'Bash(echo *)', '--', 'Use the Bash tool twice, one call after the other. First run exactly: echo expire-default . Then run exactly: echo expire-block . Do not retry a refused call. Then reply with one word: done'], false, flags('settings-expiry.json'))
    s.child.stdin.end()
    await Promise.race([s.exited, sleep(60000)])
    check('expired hold, default: the call went ahead', !!log.find(hook('PostToolUse', 'expire-default')))
    check('expired hold, onFailure block: the call was refused', !!log.find(hook('PreToolUse', 'expire-block')) && !log.find(hook('PostToolUse', 'expire-block')))
  },
  // A background session: a full interactive conversation without a terminal attached.
  async d() {
    openAuth = true
    let release; const held = new Promise(r => { release = r })
    policy = async () => { await held; return null }
    const start = await run(['--bg', '--name', 'pm-spike', ...common, '--', 'Use the Bash tool to run exactly: echo background-call . Then reply with one word: done'], 60000)
    const id = start.stdout.match(/backgrounded\W+([0-9a-f]{6,})/i)?.[1]
    note('command', { name: 'claude --bg', exit: start.code, text: (start.stdout + start.stderr).split('\n')[0] })
    if (!id) return check('background session started', false, 'see the claude --bg line in the evidence')
    try {
      await until(hook('PreToolUse', 'background-call'), 60000)
      note('connector', { action: 'state during hold', ...(await state(id)) })
      const freed = note('connector', { action: 'release' }); release()
      const ran = await until(hook('PostToolUse', 'background-call'), 30000)
      check('background session: held call waited, then ran', ran && ran.t >= freed.t)
      policy = null
      await until(hook('Stop'), 60000); await sleep(2000)
      note('connector', { action: 'state when idle', ...(await state(id)) })
      const from = log.length
      const sent = talk('Message from the user: run the command: echo background-talk')
      check('background session: woken from outside', sent && !!(await until(hook('PostToolUse', 'background-talk'), 60000, from)))
      await until(hook('Stop'), 30000, from)
    } finally {
      release()
      const stop = await run(['stop', id])
      note('command', { name: 'claude stop', exit: stop.code, text: (stop.stdout + stop.stderr).trim() })
      await sleep(2000)
      const after = await state(id)
      note('connector', { action: 'state after stop', ...after })
      check('background session: claude stop ended it', stop.code === 0 && after?.state === 'stopped')
      const rm = await run(['rm', id])
      note('command', { name: 'claude rm', exit: rm.code, text: (rm.stdout + rm.stderr).trim() })
    }
  },
}

const listen = () => new Promise((r, j) => server.once('error', j).listen(47831, '127.0.0.1', r))
await listen()
mkdirSync(join(here, 'evidence'), { recursive: true })
for (const name of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(scenarios)) {
  log = []; checks.length = 0; started = Date.now(); policy = null; openAuth = false; rejected = 0
  try { await scenarios[name]() } catch (e) { check('scenario completed', false, redact(e.message)) }
  const doc = { label: 'SPIKE: real Claude Code run, redacted', scenario: name, ran_at: new Date(started).toISOString(),
    platform: process.platform, checks: checks.map(c => ({ ...c })), hook_requests_refused: rejected, payload_fields_seen: { ...fields }, timeline: log }
  writeFileSync(join(here, 'evidence', `${name}.json`), JSON.stringify(doc, null, 1) + '\n')
}
server.close(); server.closeAllConnections()
