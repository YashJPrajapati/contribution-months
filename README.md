# Contribution months

A card for your GitHub profile that shows your contributions by month and keeps itself up to date.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/activity-dark.svg">
  <img src="assets/activity-light.svg" width="375" alt="A card with a total number of contributions and a bar for each of the last 12 months">
</picture>

The card is an image file in your own repository, redrawn once a day by GitHub Actions. No outside server draws it, so it doesn't disappear when someone else's service is down. If an update fails, the last good card stays in place.

## Use it

1. In your profile repository (the one named after your username), create `.github/workflows/card.yml`:

   ```yaml
   name: Contribution card
   on:
     schedule:
       - cron: "17 2 * * *"
     workflow_dispatch:
   permissions:
     contents: write
   jobs:
     draw:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v7
         - uses: YashJPrajapati/contribution-months@v1
   ```

2. Open the **Actions** tab, choose **Contribution card**, then **Run workflow**. This draws the first card.

3. Show the card in your `README.md`:

   ```html
   <picture>
     <source media="(prefers-color-scheme: dark)" srcset="assets/activity-dark.svg">
     <img src="assets/activity-light.svg" width="375" alt="My GitHub contributions by month">
   </picture>
   ```

There is no token to create. The workflow uses the one GitHub gives every run.

## What it counts

The card covers the current month and the 11 before it, using GitHub's GraphQL API. It counts the same contributions as the graph on your profile, so private ones are included only if you have turned on **Include private contributions on my profile**. The script asks for dates and numbers, never for repository names.

## Good to know

- Updates are committed by GitHub's own bot, so they don't add to your contributions.
- In a public repository, GitHub pauses scheduled workflows after 60 days without activity. You can turn yours back on from the **Actions** tab.

## Run the tests

```
python -m unittest
```

[MIT licence](LICENSE)
