# Before and after

Each "after" keeps every fact from the "before".

## Progress update (budget: 12 words)

Before:

> All 16 review agents are running now: 9 on the payments stack and 7 on the hotfix. I'll consolidate their findings when they report back, then fix the confirmed ones on the branches.

After:

> 16 review agents are running. I'll consolidate and fix when they report.

## Report on finished work (budget: 60 words)

Before:

> I've completed the migration of the export job. I created a new branch, moved the job to the new queue, updated the configuration, and ran the test suite, which passed. I also checked the staging logs and everything looks fine there. One thing to keep in mind: the old queue still has 40 jobs in it, so those will need to be drained before we remove it. The PR is ready for your review.

After:

> Export job moved to the new queue. Tests pass, staging logs are clean, and the PR is ready for review.
>
> Before removing the old queue, drain its 40 remaining jobs.

The list of steps taken carries nothing the reader acts on.

## Investigation summary

Before:

> I've completed a thorough investigation into the issue you reported. After carefully reviewing the logs, it appears that the problem is related to the way the export job handles timeouts. Specifically, when the export job runs for longer than 30 seconds, the HTTP client times out. When this happens, the job doesn't properly handle the timeout exception. Instead of retrying, it marks the export as failed. This is why some users are seeing failed exports. It's worth noting that this only affects large exports, since smaller exports complete well within the 30-second limit. To fix this, we could either increase the timeout or add retry logic. I'd recommend adding retry logic, as this would make the system more resilient overall.

After:

> Exports that run longer than 30 seconds fail. The HTTP client times out, and the export job marks the export as failed instead of retrying. Small exports are not affected.
>
> Fix: add retry logic to the job. Raising the timeout also works, but large exports can still fail.

## Ticket context

Before:

> As part of our ongoing efforts to improve the user experience, we have identified that there is currently an issue where users are not able to easily find the settings page. Many users have reported that they find it confusing. The settings link is located in the footer, which is not where users expect it to be. Users expect it to be in the top navigation.

After:

> Users can't find Settings because the link is in the footer. They expect it in the top navigation.

## Chat answer

Question: "Does `array_map` keep array keys?"

Before:

> Great question! When it comes to `array_map` in PHP, the behaviour regarding keys depends on how you call it. If you pass a single array, the keys are preserved. However, if you pass more than one array, the keys are not preserved and the result is re-indexed. I hope this helps!

After:

> Yes, with 1 array. With 2 or more arrays, the result is re-indexed from 0.

## Bullet list

Before:

> - The cache is not invalidated when a user updates their profile.
> - Stale profile data is shown after an update.
> - Users see their old name until the cache expires.
> - The cache TTL is 1 hour.

After:

> - Profile updates don't clear the cache, so users see old data, such as their old name, for up to 1 hour (the cache TTL).

## Walkthrough (budget: 120 words)

Question: "How does the login throttling PR work?"

Before (about 450 words): a section each for the config change, the two counters, the order of events, the reset on success, the user message, why Redis, the tests and 3 limits, with 4 to 6 long bullets per section.

After:

> It turns on Symfony's built-in login throttling; no new PHP code.
>
> - 5 failed tries per e-mail and IP, 25 per IP, per minute.
> - Counted before the password check, so blocked tries look identical.
> - A successful login resets the e-mail counter.
> - Counts live in Redis, shared by both app servers.
> - Over the limit: a translated "too many attempts" message.
>
> **Risk:** without trusted proxies, all visitors share one IP and lock each other out.
>
> 3 more (tests, remember-me logins, Redis down): say if you want them.

The risk stays in the main text. The rest waits behind "N more".

## PR description (budget: 80 words)

Before (about 220 words): 9 bullets on decisions, removed classes, translation counts, the plan file and why the test uses JSON.

After:

> Login, resend and reset no longer reveal whether an e-mail has an account.
>
> - Both login failures say "Bad credentials."; "account not active" stays.
> - Resend always answers `true`; mails only inactive accounts.
> - Removed `EmailScalar`, its only user was resend.
>
> **Merge first**: the next 3 MRs build on this branch.
>
> Refs #123

## Document with repeated sections

Before (a decision record, 3 sections):

> **Intro:** This record proposes a rule for the Orders API: every status value is lowercase snake_case. Words are separated by underscores, never by dashes. The payments team decided this for refunds; this record extends it to the whole API.
>
> **Background:** The refund endpoints were built by several people in parallel. The QA team found the same status spelled 3 ways (`on-hold`, `on_hold`, `onHold`), so every client keeps a mapping per endpoint.
>
> **Options, pros and cons:** snake_case: + same convention as field names, + valid identifier in every language, + matches existing code, - 4 endpoints rename. kebab-case: + reads like a URL, - not a valid identifier, - can't be a JSON key beside snake_case fields, - 6 endpoints rename.

After:

> **Intro:** This record extends the refunds decision to the whole Orders API.
>
> **Background:** One status has 3 spellings across refund endpoints (`on-hold`, `on_hold`, `onHold`), so every client keeps a mapping per endpoint.
>
> **Options, other pros and cons:** snake_case: + matches existing code, - 4 endpoints rename. kebab-case: + reads like a URL, - 6 endpoints rename.

The rule itself lives in the Outcome section, so the intro doesn't repeat it. The criteria table already covers "valid identifier" and "JSON key", so the pros and cons drop them. Who built it and who found it doesn't change the decision. Report: 114 → 49 words, and list those 3 removals.

## Page written through a tool (budget: 300 words)

Before: a design section is drafted straight into the wiki's update call. It has a rules list, a per-service table, a delivery table and an error table. Nobody counts it, because no chat reply is being sent. It goes live at about 900 words.

After: before the update call, the draft is saved to a temp file and measured.

> wc -w section.txt: 912 words, budget 300.

The rules list repeats the decision log, so it goes. The delivery table keeps ticket, status and links, without the explanations. The page goes live at 290 words, and every decision and link is still there.

## Chat reply with findings and options (budget: 120 words)

Before: an analysis of a suspicious API request goes out at 289 words. It has 3 reasons the client is not ours, a "not checked" paragraph, 3 blocking options with trade-offs, a declined option and a recommendation. No one counted it.

After: the draft is measured first.

> wc -w reply.txt: 289 words, budget 120.

> It is a custom client, not our site: the query has no `__typename` and the ID is a guessed URL path. Nothing in the body is malicious. Headers and IP: not checked, they are in Sentry.
>
> Recommended: block the `Electron/` user agent and require a same-origin `Origin`. Neither stops a determined scraper; rate limiting does that.
>
> 2 more (option trade-offs, declined options): say if you want them.

The answer, the risk, the gap and the next step stay. The trade-offs go behind "N more".

## Clear sentences

Before (short, but hard to read):

> Payment webhook retry queue consumer restarted, backlog cleared. Verification of failed events needed, rerun script if any missing.

After:

> I restarted the consumer that retries payment webhooks, and it cleared the backlog. Check the failed events. If any are missing, rerun the script.

The "after" is a few words longer. The subjects, articles and verbs are back, the long noun string is split, and the condition comes first.

## When not to cut

Before:

> Run the migration before deploying. The new code reads the `status` column, which the migration adds. If you deploy first, every request to `/orders` returns 500 until the migration runs.

This is already tight. Each sentence carries a different fact: the order, the reason and the impact. Leave it.
