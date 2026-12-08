# linkedin-auto-connect (netpulse)

![netpulse terminal preview](./assets/preview.png)

Clean, interactive Python CLI for **LinkedIn My Network auto-connect** with 1-step cookie/cURL auto-setup, dry-run preview, keyword filtering, and jittered pacing.

Inspired by [ConnecTinder](https://github.com/ronaksingh27/ConnecTinder), rebuilt for LinkedIn's `sdui-flagship` pagination API with a balanced-brace JSON scanner, true-color ANSI terminal UI, and safe rate limits.

## Features

- **1-Step Auto-Setup (`[03]` / `--setup`):** paste a `Cookie:` header or `Copy as cURL` from Chrome DevTools — automatically parses `JSESSIONID`, `li_at`, `bscookie`, `bcookie`, `lidc`, `timezone`, and `liap` into `.env`.
- **Dry-Run Preview (`[02]` / `--dry-run`):** inspect extracted names and headlines before sending any request.
- **Keyword Filter & Caps (`[04]` Settings):** filter by role/headline keywords, set `max_requests`, and configure randomized `min_delay`–`max_delay` pacing.
- **Balanced JSON Extractor:** replaces brittle fixed-depth regex and fixes the duplicate `SetState` payload key bug.

## Quickstart

```bash
git clone https://github.com/k9ddo/linkedin-auto-connect.git
cd linkedin-auto-connect
pip install -r requirements.txt
python main.py
```

### CLI Flags

```bash
python main.py --setup
python main.py --dry-run --limit 10 --filter "Engineer,Founder"
```

## Disclaimer

For educational and personal workflow research only. Automating LinkedIn actions can violate LinkedIn's Terms of Service; use `--dry-run` and conservative limits at your own risk.

## License

MIT
