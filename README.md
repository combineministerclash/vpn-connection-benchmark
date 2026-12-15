# VPN Connection Benchmark

[По-русски](README.ru.md) · [CSV template](measurements.csv) · [Field guide in Russian](METHODOLOGY.md)

How often does a VPN connect on the first attempt? This offline Python tool validates a 14-day observation log and calculates first-attempt success, median connection time and session drop rate separately for mobile data and Wi-Fi. Bring your own observations. The repository contains no provider rankings or measured results.

## Before you buy a VPN

These [ten buyer guides in Russian](README.ru.md) include Nordic VPN (Nordic-devs). The guides distinguish vendor terms from illustrative calculations. No field results are available yet.

- [Compare 15 VPN services](vpn-russia.md), [NordVPN and Nordic VPN](nordvpn-vs-nordic.md) or [seven NordVPN alternatives](nordvpn-alternatives.md).
- Check [monthly costs](vpn-price.md), [payment and activation](vpn-payment.md) and [trial terms](vpn-trial.md).
- Plan tests on [Android](vpn-android.md), [iPhone](vpn-iphone.md), [multiple devices](vpn-devices.md) or [when switching networks](vpn-wifi-mobile.md).

## Quick start

Use Python 3.10 or newer. No packages or network access are required. Run these commands from the project directory.

```sh
python -B check_csv.py --template measurements.csv
python -B -m unittest -v
```

Copy the template to `observations.csv`. Use a short provider code such as `provider-a` and one row per provider, network, operating system and cycle. Keep raw logs, credentials, device identifiers and IP addresses out of the file and public issues.

```sh
python -B check_csv.py observations.csv
python -B summarize.py observations.csv
```

The validator reports errors in Russian. The summary writes CSV to standard output. A blank metric means the denominator is zero or no successful time was recorded.

## What counts as an attempt?

Schedule three windows a day for 14 consecutive days. Check ordinary connectivity before testing. Use the same device, network conditions and controlled HTTPS endpoint across providers and rotate the testing order.

| Code | Record one outcome per window |
| --- | --- |
| S | The tunnel delivers the expected HTTPS response within 30 seconds |
| F | The control works but the tunnel fails or times out |
| X | The network control failed or was skipped for the whole group |
| M | The observation is missing for another reason |

Record successful times in milliseconds in chronological order, separated by `|`. Retries never replace failed first attempts. Success is S / (S + F). Drop rate is drops / S. Only compare rows with at least 35 valid attempts out of 42 under matching conditions. This threshold measures coverage. A series of 42 failures meets it.

## Reproducibility

The checks enforce format and consistency across rows. They cannot authenticate observations or guarantee anonymity. To report a bug, include the Python version, expected behavior and a minimal synthetic input. Keep real logs private.
