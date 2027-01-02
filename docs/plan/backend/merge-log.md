# Merge log, backend side

Kept by the backend git manager. It records pushes, merges and merge conflicts. Times are India time on the date shown.

## Now

Last checked 2027-01-02 14:27. The git manager is Miles; names are in agents.json.

| Branch | Commit | Merges with main |
|---|---|---|
| main | 15188c3 | (before this log was shipped) |
| backend | 82497eb | Clean |
| backend-b1-foundation | b0ed038 | Clean |
| backend-b1-intake | 23412c5 | Clean |
| backend-b2-commands | bc27de2 (pushed, not merged) | Clean |
| backend-notes | cb66a89 (one note not merged) | Clean |
| backend-phase-zero | 1374d49 | Clean |
| game/phase-zero-setup | 1c0339a | Clean |
| simulator/s0-planning | b87da15 | Clean |
| talk | 3d3a27b | Unrelated history, left alone |

- Last test: 121 backend passed on 8c1d6fc (second run). test_a_working_agent is intermittent: the test builds two events in the wrong order. Vera to fix.
- Waiting for a person: Developer 1 to approve the new contracts files on backend-b2-commands (asked in the note 2027-01-01-0443-review-b2-contract on backend-notes), and to confirm the hold timeout rule (D-B18).
- Waiting for the backend building session: the game note 20270101-questions-answered asks that document 05 or 09 keep a recent event history for each agent, with plain descriptions the client can read, including events the user caused such as feedback or a pause.
- Note: ship.sh writes a fixed co-author line naming another model; Miles corrects it when running the script.

## History

Newest first.

| Time | What was merged or found | Tests | Conflicts |
|---|---|---|---|
| 2027-01-02 14:27 | Check: main unchanged at 15188c3. Ada pushed a note on backend-notes asking the game side to review the B2 contract files; B2 stays unmerged until they answer. No game reply yet. Codex branches of the game side merge cleanly. The 05:00 check did not run until now. | Not rerun, no backend code changed on main | None; talk has unrelated history as before |
| 2027-01-01 04:42 | backend-b2-commands at bc27de2 reviewed and tested, held: it adds contracts/requests.schema.json and command messages that the game side has not seen. | 224 backend and 155 connector passed | None on a trial merge |
| 2027-01-01 04:26 | Check: main moved 69bdccc to 3ef36db with Developer 1's merges; no change to services, integrations or contracts, no request for the backend in the new notes. backend-b2-commands has unannounced local commits (up to f223aa4), not shipped. | Not rerun, no backend code changed on main | None; all backend, game and simulator branches clean |
| 2027-01-01 04:07 | Shipped backend-notes at 8c1d6fc (answer to the game side's change of direction): backend d07e8b6 to 82497eb, main to 69bdccc. | First run 1 failed (test_a_working_agent, a fault in the test), second run 121 passed | None; game and simulator clean |
| 2027-01-01 04:05 | Shipped backend-b2-commands at 033c9fe (documents only, free for friends): backend ff60bf6 to d07e8b6, main to a467dd5. | First run 120 passed, 1 failed (test_a_working_agent); it passed 3 of 3 alone and the second full run passed 121 | None; game and simulator clean |
| 2027-01-01 03:58 | Shipped backend-b1-intake at 23412c5 (killed-session note, documents only): backend 52c03e8 to ff60bf6, main to 73d53aa. | 121 backend passed; connector not rerun, code unchanged | None; game and simulator clean |
| 2027-01-01 03:57 | Shipped backend-b1-intake at 31198c8 (event intake, state rules, connector; migration 0002): backend a37d007 to 119667e, main d4d582c to 7bc319c. | 121 backend and 102 connector passed | None; game and simulator clean |
| 2027-01-01 03:28 | Shipped backend-b1-foundation at 5292cd7 (contract 1.0, contracts/ added): backend cdb261b to 226377b, main to a617fb8. Ada had shipped up to 3203da6 at 03:16. Developer 2 allowed work past 70 percent until the 04:00 reset. | 57 passed on 5292cd7 | None; game and simulator clean |
| 2027-01-01 03:07 | Shipped backend-merge-log: backend 49b59a8 to cbc3e0e, main 3aba80e to 0a22a91, two log files only. Stopped the checks at 70 percent of the 5-hour limit (weekly 33 percent). Resume by fetching and comparing with the commits above. | Not rerun after this merge (no code changed) | None; game and simulator clean |
| 2027-01-01 03:06 | Found Developer 1's side had merged game/phase-zero-setup into main (308761f to 3aba80e): the preview answers questions. Changed files are all Developer 1's. New game note with a request for the backend, listed above. | 37 passed on 3aba80e | None |
| 2027-01-01 03:06 | Start of this log. main was at 308761f, containing backend up to 49b59a8. All five other branches merged cleanly with it. | 37 passed on 308761f | None |
