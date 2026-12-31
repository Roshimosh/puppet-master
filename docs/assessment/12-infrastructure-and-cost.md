# 12. Infrastructure and estimated operating costs

Status: draft for review, 2027-01-01. Lead: Developer 2. It answers item 12 of the brief.

Prices are in US dollars, before tax, from official pages read on 2027-01-01. They are estimates for planning and not quotations. Nothing has been bought and no account has been created.

## The answer in short

The first release costs nothing to run, because it runs on the user's computer. The only possible charge is for language model reviews, which are off by default and paid through the user's own key.

A small hosted pilot would cost about $13 to $35 a month at its simplest, or $76 to $112 with a separate managed database. Neither figure includes language model use. Adding hosted Neo4j would add at least $66 a month.

For a hosted product, language model reviews cost more than servers. The choice of model changes that bill by a factor of 40, so it should be settled before any subscription price.

## Assumptions about use

These are planning assumptions (C-A-013) and not measurements. Nobody has used the product yet. A month has 22 working days.

| | Light | Typical | Busy |
|---|---|---|---|
| Agents per tenant | 2 | 5 | 12 |
| Hours each agent is active per day | 4 | 6 | 8 |
| Events per agent per active hour | 100 | 300 | 600 |
| Agent hours per month | 176 | 660 | 2,112 |
| Events per month | 17,600 | 198,000 | 1,267,200 |
| Stored size per event, with indexes (C-A-014) | 1 KB | 2 KB | 3 KB |
| Database size with 30 days of events | 0.02 GB | 0.4 GB | 3.8 GB |
| Database size with 90 days of events | 0.05 GB | 1.2 GB | 11.4 GB |

The busy case is about two events a second while all agents work. No part of the design is strained by that. The sizes stay small because contents and output are not stored. Storing them would make each event many times larger, as well as breaking the rules in document 10.

## The first release, on one computer

| Item | Requirement | Cost |
|---|---|---|
| Computer | Windows, with 8 GB of memory for the reduced design in document 04 | None |
| Python, PostgreSQL | Installed directly | None |
| Disk | Under 1 GB for the programs, plus the database sizes above (C-A-015) | None |
| Docker Desktop | Not needed. If used, it asks for 8 GB of memory, and companies with more than 250 employees or more than $10 million in yearly revenue need a paid subscription ([Docker](https://docs.docker.com/desktop/setup/install/windows-install/)). | None for a small team |
| Neo4j | Not needed. The Community Edition is free but needs at least 2 GB of memory ([Neo4j](https://neo4j.com/docs/operations-manual/current/installation/requirements/)). | None |
| Marketing site | Can wait. Amplify's Basic plan costs nothing, and it pauses instead of charging when an allowance is used up. | $0 |

## Language model reviews

Reviews check whether recorded activity fits the task. A light tenant is assumed to have one review per agent hour with 4,000 tokens in and 300 out, a typical one two reviews with 6,000 and 500, and a busy one four reviews with 10,000 and 800 (C-A-016). No discount for caching or batches is included.

| Model, price per million tokens in and out | Light | Typical | Busy |
|---|---|---|---|
| Claude Haiku 5.5, $0.10 and $0.50 | $0.10 | $1.12 | $11.83 |
| Claude Sonnet 5.6, $2 and $10 | $1.94 | $22.44 | $236.54 |
| Claude Opus 5.6, $4 and $20 | $3.87 | $44.88 | $473.09 |

The figures are per tenant per month, from [Anthropic's prices](https://platform.claude.com/docs/en/about-claude/pricing). The Haiku price applies to prompts up to 100,000 tokens. Batch processing halves each figure and suits reviews that can wait.

Start by testing whether Haiku's opinions are good enough, against examples a person has judged. Pay for a larger model only if it is measurably better. The product also needs a monthly spending limit that stops reviews, set by the user, because a fault that repeats reviews would otherwise be expensive.

## A small hosted pilot

This is for later. It assumes a few tenants in the light to typical range, one region and no promise of availability.

| Item | Simplest | With a managed database |
|---|---|---|
| Python services | One Lightsail server with 2 GB, $12, which also runs PostgreSQL | One Lightsail server with 4 GB, $24 |
| PostgreSQL | On the same server, $0 | Managed, 2 GB, $30, or $60 with a standby copy |
| Web client and site | Amplify Basic $0, or Pro $20 | Amplify Pro $20 |
| Snapshots at $0.05 per GB | $1 to $3 | $2 to $8 |
| Total per month | $13 to $35 | $76 to $112 |

Sources: [Lightsail prices](https://aws.amazon.com/lightsail/pricing/), [Lightsail databases](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-databases.html), which confirm PostgreSQL is offered, and [Amplify prices](https://aws.amazon.com/amplify/pricing/). The $15 database plan is not suitable, because its data is not encrypted.

The managed plan includes 80 GB of disk. Counting storage alone, with 30 days of events, that would hold about 20 busy tenants or 200 typical ones. How many tenants the server itself can handle must be measured.

The table leaves out a domain name, email, error monitoring, legal advice, a security test and people's time. For a real launch these will probably cost more than the servers.

### Two notes on Amplify

Amazon currently publishes two price lists. The newer one has monthly plans that include hosting, PostgreSQL and sign-in. The older [Amplify Hosting](https://aws.amazon.com/amplify/amplifyhosting/) list charges by use, for example $0.01 per build minute and $0.15 per GB sent. The table uses the newer plans. Confirm which one a new account receives.

Its included database sleeps after five minutes without traffic, and agents that send events all day would keep it awake. At the smallest size, an always-on database uses 365 capacity hours a month. Basic allows 100 and Pro 300, so Pro would cost about $6.50 more at $0.10 an hour. This only matters if an outside Python service can connect to that database, which has not been checked.

### The cost of adding the other technologies

| Technology | Extra cost per month |
|---|---|
| Neo4j, hosted | From $0.09 per GB per hour with a 1 GB minimum ([Neo4j](https://neo4j.com/pricing/)), about $66. A free plan is limited to 200,000 nodes and 400,000 relationships. At one node for each event, a typical tenant would fill it in about a month. |
| Neo4j, on our own server | At least one more server with 4 GB, $24, plus maintenance |
| Redis | Not priced, because a single backend process does not need it |
| gRPC, LangGraph, scikit-learn, D3.js | No licence cost. They add memory and maintenance. |

## Costs that grow with customers

| Cost | Grows with | Control |
|---|---|---|
| Language model reviews | Agent hours and the model chosen | Limits per plan, a cheaper model, or the customer's own key |
| Database storage | Events and days kept | Longer history as a paid feature, which fits section 8 of the brief |
| Payment fees | Revenue | Stripe's India page lists 2% for Indian cards, 3% for others and 0.7% for subscriptions ([Stripe](https://stripe.com/pricing)). Rates differ by country. |
| Support and security work | Customers | Not estimated |

A flat price that includes unlimited reviews would lose money on busy customers if a larger model were used. The number of connected agents alone is a poor basis for the price, because agent hours drive the cost. A plan should therefore limit both agents and reviews.

## Capacity and recovery

The first release needs a simple backup: a daily export that the user can switch on. The hosted pilot needs daily database snapshots, a tested restore, and encryption. A target for lost data and recovery time should be agreed before anyone pays.

Before a paid launch, a load test with synthetic events should confirm that one server can handle ten times the busy case, about 20 events a second.

## Decisions for Developer 2

1. Whether language model reviews use the customer's own key or are included in the price. The customer's own key is recommended for the first release.
2. Which host to use after the local release. No decision is needed yet. The managed database column is the recommended starting point.
3. The default number of days to keep events. Document 09 proposes 30.
4. Who approves spending, and the monthly limit. No paid service should be created without that.

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 03, 05 | One event per hook call, with 100 to 600 per agent hour | Database sizes change in proportion |
| 07 | Reviews are optional and happen one to four times per agent hour | The review costs change in proportion |
| 09 | Events are kept for 30 days without contents or output | Storage grows |
| 11 | Hosting comes after the local release | These costs begin earlier |

## Assumptions

| ID | Assumption | How to settle it |
|---|---|---|
| C-A-013 | Agent counts, active hours and event rates in the first table | Count events in real, consented sessions |
| C-A-014 | A stored event takes 1 to 3 KB with its indexes. | Load synthetic events and measure |
| C-A-015 | The installed programs take under 1 GB. | Measure the first installer |
| C-A-016 | Reviews happen one to four times per agent hour, with 4,000 to 10,000 tokens in and 300 to 800 out. | Measure when reviews are designed |
