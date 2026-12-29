# The bots

The jobs do not talk to the Web services themselves: they rely on the **bots** of [PyBots](https://github.com/dhondta/python-pybots), a Python library. A bot connects to a service, handles its authentication, its rate limits and its errors, and returns plain Python data. The job then makes a report of it.

This page presents each bot used by the available jobs, with an example that can be run on its own. It helps to understand a report, to test an API key or to [make a job](howto.md).

## Trying a bot

PyBots is already in the virtual environment made by the launcher:

```sh
$ .venv/bin/python
>>> from pybots import InternetDBBot
>>> with InternetDBBot() as bot:
...     print(bot.hosts_from_list("1.1.1.1"))
```

Or install it elsewhere with `pip install "pybots[lookalike]"`.

All the bots work the same way:

- They are used with `with`, which closes the connection at the end.
- The credentials are the first arguments. A bot raises an `APIError` if they are missing.
- The methods ending with `_from_list` take the entries as arguments, those ending with `_from_file` take the path to a file with one entry per line.
- Most of them return a dictionary by entry, **only with the entries for which something was found**.
- Many of them go on when some of the entries fail, then give the reasons in the attribute `errors`.

```python
from pybots import NetlasBot
from pybots.core.utils.api import APIError

try:
    with NetlasBot() as bot:
        hosts = bot.hosts_from_list("1.1.1.1", "8.8.8.8")
        for host, information in hosts.items():
            print(host, information['Ports'])
        for host, reason in bot.errors.items():
            print("could not check", host, "because of", reason)
except APIError as e:
    print("nothing could be checked:", e)
```

## Overview

Bot | Service | Key | Jobs
--- | --- | --- | ---
`AbuseCHBot` | URLhaus and ThreatFox | free | [abuse.ch](jobs/threats.md#abusech)
`CensysBot` | Censys Platform | token | [Censys](jobs/hosts.md#censys)
`CertSpotterBot` | Certificate Transparency | optional | [Cert Spotter](jobs/domains.md#cert-spotter)
`CVEDBAPI` | CVEDB of Shodan | no | [Vulnerabilities](jobs/vulnerabilities.md#vulnerabilities)
`DataRecoveryAPI`, `PasswordsDatabaseAPI`, `RouterPasswordsAPI` | lists of default passwords | no | [Default credentials](jobs/vulnerabilities.md#default-credentials)
`DeHashedAPI` | DeHashed | paid | [DeHashed](jobs/leaks.md#dehashed)
`DNSDBBot` | DNSDB | yes | [DNSDB](jobs/domains.md#dnsdb)
`GreyNoiseBot` | GreyNoise | optional | [GreyNoise](jobs/threats.md#greynoise)
`HaveIBeenPwnedBot` | Have I Been Pwned? | paid for the accounts | [Have I Been Pwned?](jobs/leaks.md#have-i-been-pwned)
`HunterBot` | Hunter | free | [Hunter](jobs/leaks.md#hunter)
`IntelXBot` | Intelligence X | yes | [Intelligence X](jobs/leaks.md#intelligence-x)
`InternetDBBot` | InternetDB of Shodan | no | [InternetDB](jobs/hosts.md#internetdb)
`KEVAPI` | catalog of the CISA | no | [Vulnerabilities](jobs/vulnerabilities.md#vulnerabilities)
`LeakIXBot` | LeakIX | free | [LeakIX](jobs/hosts.md#leakix)
`LookalikeBot` | DNS, with dnstwist | no | [Lookalike domains](jobs/domains.md#lookalike-domains)
`NetlasBot` | Netlas | optional | [Netlas](jobs/hosts.md#netlas)
`PublicWWWAPI` | PublicWWW | paid | [PublicWWW](jobs/websites.md#publicwww)
`PulsediveBot` | Pulsedive | optional | [Pulsedive](jobs/threats.md#pulsedive)
`PwnedPasswordsBot` | Pwned Passwords | no | [Have I Been Pwned?](jobs/leaks.md#have-i-been-pwned)
`RansomwareLiveBot` | Ransomware.live | no | [Ransomware.live](jobs/threats.md#ransomwarelive)
`SecurityTrailsBot` | SecurityTrails | yes | [SecurityTrails](jobs/domains.md#securitytrails)
`ShodanBot` | Shodan | yes | [Shodan](jobs/hosts.md#shodan)
`VirusTotalAPI` | VirusTotal | free | [VirusTotal](jobs/threats.md#virustotal)
`VulnBot` | KEV, EPSS, NVD and OSV | optional | [Vulnerabilities](jobs/vulnerabilities.md#vulnerabilities)
`WiGLEAPI` | WiGLE | free | [WiGLE](jobs/websites.md#wigle)
`ZoomEyeBot` | ZoomEye | yes | [ZoomEye](jobs/hosts.md#zoomeye)

The classes ending with `API` give access to all the calls of a service, one at a time. Those ending with `Bot` add methods for handling lists.

The [domains](jobs/domains.md#domains), [websites](jobs/websites.md#websites) and [shell](jobs/shell.md) jobs do not use any bot.

## Hosts

### `InternetDBBot`

It returns what Shodan knows of each address: ports, hostnames, software ([CPE](https://nvd.nist.gov/products/cpe)), tags and vulnerabilities.

```python
from pybots import InternetDBBot

with InternetDBBot() as bot:
    for ip, host in bot.hosts_from_list("1.1.1.1", "8.8.8.0/29").items():
        print(ip, host['ports'], host['hostnames'], host['vulns'])
```

### `ShodanBot`

It returns the services of the addresses and networks, grouped by host.

```python
from pybots import ShodanBot

with ShodanBot("my-api-key") as bot:
    for ip, host in bot.hosts_from_list("192.0.2.0/24").items():
        print(ip, host['Organization'], [service['Port'] for service in host['Services']])
```

### `CensysBot`

The organization ID, second argument, is only for the paid accounts.

```python
from pybots import CensysBot

with CensysBot("my-token", "my-organization-id") as bot:
    print(bot.hosts_from_ips("192.0.2.10", "198.51.100.0/29"))
    print(bot.hosts_from_certificates("example.com", expired=False))
```

### `NetlasBot`

It accepts IP addresses and domain names. The key can be left out.

```python
from pybots import NetlasBot

with NetlasBot("my-api-key") as bot:
    print(bot.hosts_from_list("192.0.2.10", "www.example.com"))
```

### `ZoomEyeBot`

Besides checking hosts, it can run any query of ZoomEye.

```python
from pybots import ZoomEyeBot

with ZoomEyeBot("my-api-key") as bot:
    print(bot.hosts_from_list("192.0.2.10"))
    print(bot.search('title="cisco vpn"', page_size=5)['total'])
```

### `LeakIXBot`

It separates the exposed services from the leaks.

```python
from pybots import LeakIXBot

with LeakIXBot("my-api-key") as bot:
    for domain, found in bot.domains_from_list("example.com").items():
        print(domain, len(found['services']), "services and", len(found['leaks']), "leaks")
    print(bot.subdomains("example.com"))
```

## Domains

### `CertSpotterBot`

```python
from pybots import CertSpotterBot

with CertSpotterBot() as bot:
    print(bot.names_from_list("example.com"))
    for certificate in bot.certificates_from_list("example.com", days=30).get("example.com", []):
        print(certificate['not_before'], certificate['issuer'], certificate['names'])
```

### `DNSDBBot`

It works in both ways: from the domains to their names and from the addresses to the names that point to them.

```python
from pybots import DNSDBBot

with DNSDBBot("my-api-key") as bot:
    print(bot.names_from_list("example.com", days=30))
    print(bot.names_from_ips("192.0.2.0/24", days=30))
    print(bot.quota())
```

### `SecurityTrailsBot`

```python
from pybots import SecurityTrailsBot

with SecurityTrailsBot("my-api-key") as bot:
    print(bot.names_from_list("example.com"))
    print(bot.addresses_from_list("www.example.com"))
    print(bot.usage())
```

### `LookalikeBot`

It can be limited to some algorithms, which is much faster.

```python
from pybots import LookalikeBot

with LookalikeBot() as bot:
    for domain in bot.lookalikes_from_list("example.com", fuzzers=["transposition"]).get("example.com", []):
        print(domain['domain'], domain['fuzzer'], domain.get('dns_a'), domain.get('dns_mx'))
```

## Leaks

### `HaveIBeenPwnedBot`

The breaches of the websites are free, those of an email address require a key.

```python
from pybots import HaveIBeenPwnedBot

with HaveIBeenPwnedBot() as bot:
    for breach in bot.breaches_from_list("adobe.com")['adobe.com']:
        print(breach['Title'], breach['BreachDate'], breach['PwnCount'])

with HaveIBeenPwnedBot("my-api-key") as bot:
    print(bot.breachedaccount("john.doe@example.com"))
```

### `PwnedPasswordsBot`

It only sends the first characters of the hash of the passwords.

```python
from pybots import PwnedPasswordsBot

with PwnedPasswordsBot() as bot:
    print(bot.check_from_list("password1", "Av3ryl0ng4nds3cur3p4ssw0rd!"))  # ['password1']
    print(bot.count("password1"), "times")
```

### `DeHashedAPI`

It returns the leaked entries, **including the passwords**.

```python
from pybots import DeHashedAPI

with DeHashedAPI(api_key="my-api-key") as bot:
    for entry in bot.search.domain("example.com", size=100):
        print(entry.get('email'), entry.get('database_name'))
```

### `HunterBot`

```python
from pybots import HunterBot

with HunterBot("my-api-key") as bot:
    for email in bot.emails_from_list("example.com", limit=10).get("example.com", []):
        print(email['Email'], email['Position'], email['Sources'])
    print(bot.account())
```

### `IntelXBot`

```python
from pybots import IntelXBot

with IntelXBot("my-api-key") as bot:
    print(bot.documents_from_list("example.com", limit=20))
    print(bot.phonebook("example.com", "emails"))
```

## Threats

### `AbuseCHBot`

It groups two services, also available on their own as `urlhaus` and `threatfox`.

```python
from pybots import AbuseCHBot

with AbuseCHBot("my-auth-key") as bot:
    for host, found in bot.hosts_from_list("example.com", "192.0.2.10").items():
        print(host, found['urls'], found['iocs'])
    print(bot.threatfox.hash("44d88612fea8a8f36de82e1278abb02f"))
```

### `GreyNoiseBot`

It only returns the addresses that were seen scanning the Internet.

```python
from pybots import GreyNoiseBot

with GreyNoiseBot() as bot:
    print(bot.scanners_from_list("192.0.2.10"))
```

### `PulsediveBot`

The lowest risk to be reported can be chosen: `unknown`, `none`, `very low`, `low`, `medium`, `high` or `critical`.

```python
from pybots import PulsediveBot

with PulsediveBot() as bot:
    print(bot.risks_from_list("example.com", minimum="none"))
```

### `RansomwareLiveBot`

```python
from pybots import RansomwareLiveBot

with RansomwareLiveBot() as bot:
    print(bot.recent_victims("acme", "example.org"))
    print(len(bot.country("BE")), "victims in Belgium")
```

### `VirusTotalAPI`

```python
from pybots import VirusTotalAPI

with VirusTotalAPI("my-api-key") as api:
    report = api.file.report("275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f")
    print(report.get('positives'), "detections out of", report.get('total'))
    print(api.domain.report("example.com").get('detected_urls'))
```

## Vulnerabilities

### `VulnBot`

It merges four databases and returns the riskiest vulnerabilities first.

```python
from pybots import VulnBot

with VulnBot() as bot:
    for v in bot.from_list("CVE-2024-3094", "CVE-2021-44228"):
        print(v['id'], v['exploited'], v['ransomware'], v['epss'])
    for v in bot.from_packages("jinja2==2.10"):
        print(v['id'], v['packages'])
    for v in bot.from_packages("lodash==4.17.15", ecosystem="npm"):
        print(v['id'], v['packages'])
```

### `KEVAPI` and `CVEDBAPI`

```python
from pybots import CVEDBAPI, KEVAPI

with KEVAPI() as api:
    recent = sorted(api.catalog(), key=lambda v: v['dateAdded'])[-3:]
    print([(v['cveID'], v['vendorProject'], v['product']) for v in recent])

with CVEDBAPI() as api:
    print([v['cve_id'] for v in api.product("nginx")])
```

### `DataRecoveryAPI`, `PasswordsDatabaseAPI`, `RouterPasswordsAPI`

```python
from pybots import PasswordsDatabaseAPI

with PasswordsDatabaseAPI() as api:
    for entry in api.credentials("zyxel")['data']:
        print(entry)
```

## Websites and networks

### `PublicWWWAPI`

```python
from pybots import PublicWWWAPI

with PublicWWWAPI("my-token") as api:
    found = api.search('"UA-12345-1"')
    print(found['total'], [website['url'] for website in found['results']])
```

### `WiGLEAPI`

```python
from pybots import WiGLEAPI

with WiGLEAPI("my-api-name", "my-api-token") as api:
    for network in api.search(ssid="ACME-Corp", country="BE")['results']:
        print(network['netid'], network['encryption'], network['city'])
```

## Bots without job

PyBots has more bots, e.g. for FTP, IRC, SMTP or CTF platforms, which can be used in [your own jobs](howto.md). See its [documentation](https://python-pybots.readthedocs.io/en/latest/). Some security services have no job because these cannot be used automatically anymore: GhostProject (paid), CIRT.net (blocks the bots) and SaynamWeb (requires a Google account).
