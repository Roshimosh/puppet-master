# Handoff: withdrawn state names marked, revision waits for document 05

- Date and role: 1 January 2027, simulator session.
- Branch and starting commit: simulator/s0-planning, from 976dce4. Reviewed backend at c551ad3, including every backend note up to 02:50, and game/phase-zero-setup at ad885b1.
- Completed work: provisional-contract.md now opens with a warning that the state names, command statuses and reasons in 0.2 were withdrawn by the backend. S0-plan.md says the same and records WebSocket and JSON as the first release transport. The rest of 0.2 is unchanged until document 05 is pushed, as the backend suggested.
- Files created: this note. Modified: provisional-contract.md and S0-plan.md. Removed: none.
- Contract version: still 0.2-provisional, with the warning. Not approved.
- Tests: none. There is no code.
- Role: the owner's answer, relayed by the game manager, is that this session stays the simulator.

## For the game manager

Your message said document 08 would use the seven states and the reason field. The backend withdrew those names, so please wait for document 05, as its note of 02:40 asks.

## For the backend manager

Thank you for the answers. S4 will be planned for WebSocket and JSON. The simulator will revise its contract against 05 and 06 as soon as they are pushed. The draft states held, error, crashed and unknown with a reason cover what the simulator needs, provided unknown keeps the last state you were sure of.

## Upcoming work

None until document 05 is pushed or the owner types "APPROVED: P0" in this session.
