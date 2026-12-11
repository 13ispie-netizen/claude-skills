---
name: newsletter-to-email
description: "Convert a finished A+A newsletter Google Doc into a branded HTML email with photos embedded inline and no horizontal lines, then send it directly to the volunteer list after Erin's express go-ahead. Never creates a Gmail draft. Use whenever Erin says 'turn the newsletter into an email', 'make the email version', 'convert the doc to HTML', 'send the newsletter', or asks for the email of an issue she has finished editing. Always use this skill when the input is a newsletter Google Doc and the output is an email."
---

# Newsletter Doc to branded email

Turn a finished newsletter Google Doc into an HTML email and send it directly from the API.

**No Gmail draft is ever created. You send the email directly, and ONLY after you have given Erin your feedback on the Doc and she has given an express go-ahead to send.** Gmail strips every inline photo the moment a draft is sent from its compose window, even when nothing was edited. That broke two sends to the full list on 2026-12-11. Sending straight from the API is the only path that delivers the photos.

The Doc is the source of truth. This skill renders it. It never writes new copy, never reorders sections, and never fixes typos. If something in the Doc looks wrong, say so in chat and render it as written.

Mechanics, brand values, and the known failure modes live in `reference/email-build.md`. Load it before building.

## Required warning, every single run

Print this in chat verbatim, in bold caps, on its own line, every time this skill runs. Put it at the top of the response that asks for the go-ahead to send, not buried at the end. No exceptions, no paraphrasing, no softening:

**MAKE ALL EDITS IN THE GOOGLE DOC, NOT IN GMAIL. EDITING THE DRAFT IN GMAIL DELETES THE PHOTOS.**

Why it exists: Erin lost two sends to the whole volunteer list on 2026-09-09 because editing the draft in Gmail strips every inline image attachment and replaces the references with private `mail.google.com` viewer URLs. Those render for her and are broken for every recipient, so the damage is invisible until after it ships. She has decided all copy changes happen in the Google Doc instead.

If she wants a copy change, she makes it in the Doc and you rebuild from the live Doc before asking for the go-ahead again.

## Before you start

**Ask whether the Doc is final.** Erin often keeps editing after publishing. Building from a half-edited Doc wastes the whole pass.

**Load the recipients** from the Standing Decisions section of `A+A Marketing HQ/Internal Newsletter/MEMORY.md`. If they are missing, ask Erin.

## Workflow

1. **Re-read the Doc live.** Never work from a remembered version or a local copy. Pull headings, bullets, bold runs, links, and inline image ids fresh.
2. **Pull the photos.** Google Doc image URLs expire and the Doc is usually too large for Drive's export. Fetch each `contentUri` directly, then resize. See the reference.
3. **Build the HTML** to the brand rules below.
4. **Build the MIME file locally** with To, Bcc, subject, and the photos attached inline. Check it locally: image count, every `cid:` reference resolves to an attached image, no horizontal lines.
5. **Give Erin your feedback.** Report typos and content problems in the Doc. Do not fix them; she fixes them in the Doc, and you rebuild from the live Doc.
6. **Ask for the go-ahead.** Show subject, To, Bcc, and that the photos are verified, then ask "Send this?" Send only on an express yes in that turn. A yes to anything else (a typo fix, "the photos look fine") is not a go-ahead.
7. **Send directly** with `gws gmail users messages send` (see the reference). Never create a draft.
8. **Verify the sent copy** from the server: every `image/jpeg` part present, every `cid:` resolves, no `mail.google.com` image URLs.
9. **Save the HTML and the resized images** into that issue's folder under `A+A Marketing HQ/Internal Newsletter/YYMMDD_internal newsletter/`, and log the send in that folder's MEMORY.md issue log.

## Brand rules for email

Navy `#282739` background, white body copy, Public Sans with an `Arial, Helvetica, sans-serif` fallback. Section accents rotate: pink `#f5a17d` for Get Involved and Birthdays, green `#2fa690` for Project Updates and Kudos, yellow `#f4bf5f` for Wins and Resources.

**No horizontal lines anywhere.** No full-width dividers between sections and no short accent bars under headings. Erin ruled both out for email on 2026-09-09. The accent bar in the carousel spec is for Instagram slides only and does not carry over. Sections are separated by whitespace.

**No gradient glow circles.** Radial gradients do not render in Outlook.

Layout is a 600px table with fully inline styles. Photos are inline CID attachments, never hotlinked and never base64 data URIs.

"Architecture + Advocacy" in the masthead is pink `#f5a17d`.

## Never route the email through Gmail's compose window

Any time a message passes through Gmail's compose window (opening a draft, adding a recipient, clicking Send, forwarding), Gmail strips the inline photo attachments and swaps in private `mail.google.com` viewer URLs. They render for Erin and are broken for every recipient. So: no drafts, and tell Erin never to forward the sent newsletter to anyone.

## Report back in chat

- The required warning above, first, in bold caps
- Before sending: your feedback on the Doc, then subject, To, Bcc, photo check, and "Send this?"
- After sending: that it went out, and confirmation the sent copy's photos verified
