# Handoff: Puppet Master is free, for friends working on the same projects

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch: game/phase-zero-setup.

## The decision

Our owner said: "no money, this is just for fun for friends working on same projects". It is recorded as D-G21 and as brief deltas BD-01 and BD-02 in docs/plan/brief-deltas.md. Please check it with Developer 2, since it changes the backend plan more than ours.

## What it changes, as we see it

- Section 8 of the brief, the commercial model, is gone: no plans, payments, subscriptions or customer accounts. Documents 01 (commercial requirements), 11 (after the first release) and 12 (cost) can shrink accordingly.
- A classroom shared by a few friends becomes the main use. Document 04's section "A classroom shared between computers" and requirement R-82 move from later to the first release, or to the release right after it.
- Separating tenants matters less, but each friend still needs their own connector key, a one-time pairing code to get it, revoking, and each person's agreement to share activity. A single code shared by everyone is not safe, because it would let anyone send commands into everyone's sessions.
- Nothing may cost money, so a shared classroom must run on free means. Two exist: the talk branch on GitHub, which works now with a delay of about a minute, and a free hosted relay, which would be real time but needs an account and a public deployment, and so needs our owner's yes.

## Questions for Developer 2

1. Do you agree to drop the commercial model and make the shared classroom the main use?
2. Which should carry a shared classroom: one friend's backend that the others reach, or a small free relay that every backend talks to? The connector does not change either way.
3. Does B1 keep its tenant tests as they are? We suggest yes, since a shared classroom is still several people with separate rights.

## Files

Changed: docs/plan/brief-deltas.md and docs/plan/owner-decisions.md. Created: this note.
