# Updating the wedding site

All the words on the site (names, date, venue, schedule, RSVP link) live in **one file: `content.js`**.
You never need to touch the other files to change information.

## Change a detail (2 minutes, works from a phone too)

1. Open the repository on github.com and click **`content.js`**.
2. Click the **pencil** icon (Edit).
3. Change only the text **between the quotes**. For example:
   `place: "Bergamo, Italy",` becomes `place: "Bergamo, Italy · Villa …",`
4. Click **Commit changes…**, then **Commit changes** again.
5. Wait about a minute and refresh the site.

Unknown facts can be written as `"TBD"`; the check lists any that remain.
Any other text can be left empty as `""` and the site simply hides it (names, date and place must be filled in).
`<sup>th</sup>` in the date just makes the small raised "th"; keep it or delete it.

## Switch the animations on or off

In `effects`, write `true` (on) or `false` (off), **without quotes**:
`intro: false,` turns off the crochet intro; `crochetNames: false` shows the names in plain type.

## The three rules for editing

- Keep the **quotes** around every piece of text: `"like this"`.
- Keep the **comma** at the end of each line.
- To use a quote mark inside text, write `\"` or use typographic quotes “ ”.

## If something goes wrong

Every save is checked before it goes online. If you made a typo, **the old site stays up**
and GitHub shows a red ✗ next to your change. Click the ✗, open **Details**, and it tells you
the line to fix (for example `typo near line 14`). Fix it the same way and save again.

To undo a change completely: **History** (clock icon on the file) → pick the earlier version →
copy its text back.

## Add or swap a photo

1. Resize it to about 1300 px on the long side (any photo app can do this).
2. Open the folder `assets/img`, click **Add file → Upload files**, and upload it.
3. In `content.js`, change the photo's file name, e.g. `"assets/img/photo-new.jpg"`.

## One-time setup (already done once the site is live)

Settings → Pages → **Source: GitHub Actions**. After that, every save publishes automatically.
The address will be `https://<github-username>.github.io/<repository-name>/`; a custom domain
like `ana-and-….com` can be added later under the same Settings → Pages.
