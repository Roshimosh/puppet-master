// SPIKE, not product code. The two command hooks that settings.json starts.
//   event  forwards the hook payload (SessionStart does not accept HTTP hooks)
//   wait   waits for a message from the test connector, then exits 2, which wakes the session
const base = 'http://127.0.0.1:47831'
const headers = { Authorization: `Bearer ${process.env.PM_SPIKE_TOKEN ?? ''}` }
let input = ''
for await (const chunk of process.stdin) input += chunk
try {
  if (process.argv[2] === 'event') {
    await fetch(`${base}/hook`, { method: 'POST', headers, body: input })
  } else {
    const message = await (await fetch(`${base}/wait`, { headers })).text()
    if (message) {
      process.stderr.write(message)
      process.exitCode = 2
    }
  }
} catch {
  // Connector absent: say nothing and let the agent carry on.
}
