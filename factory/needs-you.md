# Asking Sergey for something ("Где нужно ваше участие")

The dashboard section **Где нужно ваше участие** is live: it lists every open issue (and PR) labelled `status:needs-sergey` in the factory repos. Nothing else feeds it. `factory/status.json` → `needsYou` is only a fallback shown when the live list can't load, so don't rely on it.

## When an agent needs Sergey (a setting, a secret, a review on his phone, a sign-up)

Open an issue in the repo the work belongs to, labelled `status:needs-sergey`:

```
Title: what Sergey must do, in Russian, verb first ("Разрешить все actions в gym-tracker")
Body:
Now: yes            # optional: it blocks work right now
When: 22 дек        # optional: from when / by when; default "Когда сможете"
Time: 10 мин        # optional: how long it takes him
One plain line in Russian: why and where (link). This line is shown on the dashboard.
Steps, links, screenshots below.
```

## Keeping it current

- **Close the issue** as soon as the thing is done (or no longer needed). Sergey can also press **Сделано** on the dashboard, which comments and closes it.
- Re-check your open `status:needs-sergey` issues whenever you report progress; never leave one open for something already done.
- PRs with the label are shown without the button; a PR that also has `needs-decision` appears only under **Нужно ваше решение**.
