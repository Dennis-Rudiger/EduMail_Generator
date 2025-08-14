![Capture](https://user-images.githubusercontent.com/62610377/93969571-e73c6d80-fd8b-11ea-8a1f-55677bc484f2.PNG)

# Edu-Mail-Generator
Generate Free Edu Mail(s) within minutes

## ***Requirements***

- Python `3.7 or >`
- Python `pip`

## ***Installation***

Windows PowerShell:

```
## Windows setup (PowerShell)

```
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -3 -m pip install --upgrade pip
pip install -r requirements.txt
python setup.py
```

## Running

Quick run (uses Selenium Manager; no manual drivers):

```
python .\bot.py --college-id 2 --email you@example.com --browser chrome
```

Headless:

```
python .\bot.py --college-id 2 --email you@example.com --browser chrome --headless
```

Legacy/manual drivers (not recommended):

- ChromeDriver/GeckoDriver can be downloaded to `webdriver/`. The legacy helper under `__dwnldDrivers` can detect browser versions, but Selenium Manager already handles this. Prefer Quick run.

## Smoke test (dry run)

Validate inputs, load WebDriver only, and exit before navigation:

```
python .\bot.py --dry-run --browser chrome --headless
```
Expected output includes WebDriver capabilities (browser name/version).
py -3 .\setup.py
```

This installs required packages and uses Selenium Manager (built into Selenium 4.6+) to auto-manage browser drivers. No manual driver downloads needed.

## ***Usage***

Run either of the following:

```
py -3 .\bot.py
# or use the packaged bot.exe
```

Follow the prompts in terminal. Make sure you ran `setup.py` first to create `prefBrowser.txt` with your chosen browser.

### Troubleshooting: Proxy or VPN detected

If you see an error page on opencccapply.net about a proxy connection being detected, do the following:

- Disable any VPNs, Tor, or anonymizing browser extensions.
- Clear system proxy on Windows:
	- Settings > Network & Internet > Proxy > Turn off “Use a proxy server”.
- Clear environment proxy variables before running:

```
set HTTP_PROXY=
set HTTPS_PROXY=
set http_proxy=
set https_proxy=
set ALL_PROXY=
set all_proxy=
set NO_PROXY=
set no_proxy=
```

This project’s launcher also forces a direct connection (no proxy) for Chrome/Firefox to help avoid this block.

## ***Features***

- One click install/setup.
- No programming knowledge needed (other then python3 with pip installed).
- Use a virtual environment. Dependencies are pinned in `requirements.txt`.

## Troubleshooting

- Selenium 4 API mismatch
	- Error: AttributeError/ImportError on Selenium classes
	- Fix: Ensure `pip show selenium` reports a 4.x version within the pinned range. Reinstall requirements inside the virtual environment.

- Driver version mismatch (legacy/manual only)
	- Error: Session not created / incompatible driver
	- Fix: Use Quick run with Selenium Manager, or download matching driver for your browser version. On Chrome, match major version (e.g., 126.x).

- Blocked downloads / proxy/VPN detection
	- Symptoms: Network blocked, “Proxy or VPN detected” page
	- Fix: Disable VPN/proxy at OS level; ensure environment variables like HTTP(S)_PROXY are unset. The bot forces direct connection, but system proxies can still block.

- Changed selectors / site layout
	- Symptoms: NoSuchElementException on “Create Account” or similar
	- Fix: Our landing navigation uses multiple strategies and dumps `debug_landing.html` and `debug_landing.png` on failure. Share those artifacts for selector updates.

- OneDrive/controlled folder access
	- Issue: Output files not appearing or delayed
	- Fix: Outputs default to `%LOCALAPPDATA%\\EduMailGenerator`. Override with `--out-file` if needed.
- Setup uses Selenium Manager to install and manage compatible webdrivers automatically.
- Many more features.

## ***Why should you use it ?***

- It saves the time by doing the work for you (It usually takes 10 to 15 minutes to fill a form manually)
- No limit on creating edu mails. You can create as much as you need (preferred to use in limits)
- Many benefits of having an edu mail like `Spotify 50% off` `Apple music 50% off` `Discount on Adobe CC` `Free amazon prime` and many more
