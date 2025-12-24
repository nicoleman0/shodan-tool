# Shodan Tool

A simple CLI to interact with the Shodan.io API: initialize your API key, run ad-hoc searches, and execute preset queries.

## Quickstart

1. Create/activate a virtualenv (already done) and install deps:

```bash
pip install -r requirements.txt
```

2. Initialize with your API key (stores it in `.env`):

```bash
python -m shodan_tool.cli init
```

3. Run a search:

```bash
python -m shodan_tool.cli search 'port:3389 product:Remote Desktop' --limit 20 --fields ip_str,port,org
```

4. List and run presets:

```bash
python -m shodan_tool.cli presets list
python -m shodan_tool.cli presets run exposed_elasticsearch --limit 25 --output results/elasticsearch.json
```

## Commands

- `init`: Prompt for and save `SHODAN_API_KEY` into `.env`.
- `search`: Execute a Shodan search and print/save results.
- `presets list`: Show available preset queries.
- `presets run <name>`: Execute a named preset and optionally save results.

## Configuration
- API key is read from environment `SHODAN_API_KEY` or `.env` in the project root.
- Presets are defined in `shodan_tool/presets.yaml`.

## Notes
- Be mindful of your Shodan API plan limits.
- The `fields` option filters output keys client-side for readability.

## Troubleshooting
- 403 Forbidden on search: Your account may not have access to the host search API or you may be out of query credits. Run:

```bash
python -m shodan_tool.cli status
```

This prints API info (credits/limits). Upgrade your Shodan plan if required.

- macOS OpenSSL warning (urllib3): You may see a LibreSSL warning; it’s informational and searches still work. To suppress temporarily:

```bash
export PYTHONWARNINGS="ignore::urllib3.exceptions.NotOpenSSLWarning"
```
