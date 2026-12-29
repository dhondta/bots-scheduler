# Threats and reputation

These jobs tell whether your hosts or files are linked to malicious activities, and whether an organization was attacked.

A host of yours in these reports is usually **compromised** or used by somebody else.

See [*Available jobs*](../jobs.md) for how to add a job, and for what the arguments and the sample reports mean.

## abuse.ch

[abuse.ch](https://abuse.ch/) runs several databases about malware. These jobs use [URLhaus](https://urlhaus.abuse.ch/) (URLs distributing malware) and [ThreatFox](https://threatfox.abuse.ch/) (indicators of compromise).

!!! note "Auth-Key required"
    
    Get an Auth-Key for free on the [authentication portal](https://auth.abuse.ch/).

### abuse.ch - Hosts linked to malware check

It checks whether your hosts distribute malware or control infected computers.

Argument | Type | Example
--- | --- | ---
abuse.ch Auth-Key | text | `my-auth-key`
List of IP addresses, hostnames and domains | data file | `hosts.txt`

Data file `hosts.txt`:

```
192.0.2.10
www.example.com
example.org
```

**Criticity**: critical.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "abuse.ch - Hosts linked to malware check",
        "job_class_string": "jobs.abusech.AbuseCHJob",
        "pub_args": ["my-auth-key", "hosts.txt"],
        "hour": "*/6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts linked to malware according to abuse.ch**
    
    **192.0.2.10**
    
    *Indicators of compromise (ThreatFox)*:
    
    Indicator | Threat | Malware | Confidence (%) | First seen
    --- | --- | --- | --- | ---
    192.0.2.10:8080 | botnet\_cc | Emotet | 100 | 2026-12-26 17:40:02 UTC
    
    **www.example.com**
    
    *Malicious URLs (URLhaus)*:
    
    URL | Status | Threat | Tags | Date added
    --- | --- | --- | --- | ---
    http://www.example.com/wp-content/inv.zip | online | malware\_download | emotet, zip | 2026-12-27 08:15:04 UTC
    

**Good to know**: `online` means that the file could still be downloaded at the last check of URLhaus. The networks are not supported: list the addresses.

### abuse.ch - Malicious files check

It searches for the hashes of files, e.g. those of the attachments blocked by your mail server. The files themselves are never sent.

Argument | Type | Example
--- | --- | ---
abuse.ch Auth-Key | text | `my-auth-key`
List of MD5 or SHA-256 hashes | data file | `hashes.txt`

Data file `hashes.txt`:

```
# MD5 or SHA-256
44d88612fea8a8f36de82e1278abb02f
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "abuse.ch - Malicious files check",
        "job_class_string": "jobs.abusech.AbuseCHFilesJob",
        "pub_args": ["my-auth-key", "hashes.txt"],
        "hour": "*/6",
        "minute": "10"
    }
    ```

??? example "Sample report"
    
    **Malicious files according to abuse.ch**
    
    Entry | Malware | Type | First seen | Indicators
    --- | --- | --- | --- | ---
    44d88612fea8a8f36de82e1278abb02f | Emotet | exe | 2026-12-20 10:00:00 | 44d88612fea8a8f36de82e1278abb02f

This makes the list of the hashes of a folder:

```sh
$ sha256sum /path/to/folder/* | cut -d' ' -f1 > hashes.txt
```

## GreyNoise

[GreyNoise](https://www.greynoise.io/) listens to the computers that scan the Internet.

!!! warning "Rate limit"
    
    The free searches are limited to about 50 addresses per week. The API key is optional. Use a short list and a weekly schedule.

### GreyNoise - Hosts scanning the Internet check

It checks whether your IP addresses were seen scanning the Internet. Unless you run scans yourself, this is a sign of compromise.

Argument | Type | Example
--- | --- | ---
List of IP addresses or networks | data file | `ips.txt`
GreyNoise API key | text, optional | &nbsp;

Data file `ips.txt`:

```
192.0.2.10
192.0.2.11
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "GreyNoise - Hosts scanning the Internet check",
        "job_class_string": "jobs.greynoise.GreyNoiseJob",
        "pub_args": ["ips.txt"],
        "day_of_week": "fri",
        "hour": "7",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts seen scanning the Internet by GreyNoise**
    
    Entry | Classification | Name | Last seen | Link
    --- | --- | --- | --- | ---
    192.0.2.11 | malicious | unknown | 2026-12-27 | https://viz.greynoise.io/ip/192.0.2.11

**Good to know**: Look for an infected computer or device behind this address, e.g. in the logs of the firewall.

## Pulsedive

[Pulsedive](https://pulsedive.com/) rates the risk of IP addresses, domains and URLs from many sources. The API key is **optional**. Without it, the number of requests is more limited.

### Pulsedive - Risky hosts and URLs check

It checks the risk of your hosts, or of those found in your logs. Only those with at least a low risk are listed ; the unknown ones are not.

Argument | Type | Example
--- | --- | ---
List of IP addresses, domains and URLs | data file | `indicators.txt`
Pulsedive API key | text, optional | &nbsp;

Data file `indicators.txt`:

```
192.0.2.10
example.org
https://www.example.com/login
```

**Criticity**: medium by default ; the risk given by Pulsedive is used.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Pulsedive - Risky hosts and URLs check",
        "job_class_string": "jobs.pulsedive.PulsediveJob",
        "pub_args": ["indicators.txt"],
        "hour": "12",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Risky hosts and URLs found on Pulsedive**
    
    Entry | Risk | Factors | Threats | Feeds | Seen
    --- | --- | --- | --- | --- | ---
    example.org | high | found in threat feeds | Zeus | Zeus Bad Domains | 2026-10-20 23:11:16

## Ransomware.live

[Ransomware.live](https://www.ransomware.live/) follows the websites where the ransomware groups publish their victims. It needs **no account**.

In the lists of organizations, an entry is the name or the domain of an organization. It must match whole words, e.g. `acme` finds *ACME Corp* but not *Acmeville*.

!!! warning "Personal use only"
    
    The free API is not for corporate or business use.

When the [profile of your organization](../server.md#organization) is set, the reports have a column *Relevance* that raises the criticity of the victim, if it is lower:

Relevance | Criticity | When
--- | --- | ---
Your organization | critical | the name or the domain is yours
Same sector and country | medium | one of your sectors and one of your countries
Same sector | low | one of your sectors

### Ransomware.live - Recent victims check

It searches for organizations, e.g. your suppliers, among the last 100 victims. This covers a few days only, hence it should run at least once a day.

Argument | Type | Example
--- | --- | ---
List of names or domains of organizations | data file | `suppliers.txt`

Data file `suppliers.txt`:

```
# Our suppliers
acme
example.org
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Ransomware.live - Recent victims check",
        "job_class_string": "jobs.ransomwarelive.RansomwareRecentVictimsJob",
        "pub_args": ["suppliers.txt"],
        "hour": "*/8",
        "minute": "20"
    }
    ```

??? example "Sample report"
    
    **Recent victims found on Ransomware.live**
    
    **acme**
    
    Victim | Domain | Group | Sector | Country | Attack date | Discovered | Details
    --- | --- | --- | --- | --- | --- | --- | ---
    ACME Corp | acme.example | examplegroup | Healthcare | BE | 2026-12-26 | 2026-12-27 | https://www.ransomware.live/id/example
    

**Good to know**: These are the claims of criminals, sometimes false: contact the organization before drawing conclusions.

### Ransomware.live - All victims search

It searches among all the known victims, e.g. before signing with a new supplier. It takes one minute per organization, because of the rate limit of the service.

Argument | Type | Example
--- | --- | ---
List of names or domains of organizations | data file | `suppliers.txt`

Data file `suppliers.txt`:

```
acme
```

**Criticity**: medium.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Ransomware.live - All victims search",
        "job_class_string": "jobs.ransomwarelive.RansomwareVictimsJob",
        "pub_args": ["suppliers.txt"],
        "day": "1",
        "hour": "1",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Victims found on Ransomware.live**
    
    **acme**
    
    Victim | Domain | Group | Sector | Country | Attack date | Discovered | Details
    --- | --- | --- | --- | --- | --- | --- | ---
    ACME Corp | acme.example | examplegroup | BE | 2023-04-02 | 2023-04-03 | https://www.ransomware.live/id/example
    

### Ransomware.live - New victims of a country

It lists the victims of a country, given by its code, discovered during the last days. It needs no data file. The service only provides the last ones (about 200) ; the report tells when these do not cover the whole period.

Argument | Type | Example
--- | --- | ---
Country code, e.g. BE | text | `BE`
Number of days | number, from 1 to 90 | `1`

**Criticity**: info ; higher according to the [profile of your organization](#ransomwarelive).

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Ransomware.live - New victims of a country",
        "job_class_string": "jobs.ransomwarelive.RansomwareCountryJob",
        "pub_args": ["BE", 1],
        "hour": "8",
        "minute": "50"
    }
    ```

??? example "Sample report"
    
    **New victims on Ransomware.live**
    
    Victim | Domain | Group | Sector | Country | Attack date | Discovered | Details
    --- | --- | --- | --- | --- | --- | --- | ---
    Example Hospital | hospital.example | examplegroup | Healthcare | BE | 2026-12-27 | 2026-12-28 | Claimed 120 GB of data

### Ransomware.live - New victims of your sector

It lists the victims with the same sector of activity as your organization, whatever their country, discovered during the last days. The sectors must be set in the [profile of your organization](../server.md#organization), otherwise the job fails. It needs no data file.

The service only provides the last 100 victims, i.e. a few days: prefer a daily job. The report tells when these do not cover the whole period.

Argument | Type | Example
--- | --- | ---
Number of days | number, from 1 to 7 | `1`

**Criticity**: low ; higher according to the [profile of your organization](#ransomwarelive).

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Ransomware.live - New victims of your sector",
        "job_class_string": "jobs.ransomwarelive.RansomwareSectorJob",
        "pub_args": [1],
        "hour": "8",
        "minute": "55"
    }
    ```

??? example "Sample report"
    
    **New victims in the sector: Healthcare**
    
    Victim | Relevance | Domain | Group | Sector | Country | Attack date | Discovered | Details
    --- | --- | --- | --- | --- | --- | --- | --- | ---
    Example Hospital | Same sector and country | hospital.example | examplegroup | Healthcare | BE | 2026-12-27 | 2026-12-28 | Claimed 120 GB of data
    Example Clinic | Same sector | clinic.example | examplegroup | Healthcare | US | 2026-12-26 | 2026-12-28 | Claimed 40 GB of data

## VirusTotal

[VirusTotal](https://www.virustotal.com/) checks files and URLs with dozens of antiviruses.

!!! note "API key required"
    
    The API key is free with an account. It is limited to 4 requests per minute, for non-commercial use only: a list of 100 entries takes 25 minutes.

### VirusTotal - Malicious URLs of hosts check

It lists the URLs of your hosts that are detected as malicious. The list holds IPv4 addresses and domains.

Argument | Type | Example
--- | --- | ---
VirusTotal API key | text | `my-api-key`
List of IP addresses and domain names | data file | `hosts.txt`

Data file `hosts.txt`:

```
192.0.2.10
example.com
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "VirusTotal - Malicious URLs of hosts check",
        "job_class_string": "jobs.virustotal.VirusTotalHostsJob",
        "pub_args": ["my-api-key", "hosts.txt"],
        "hour": "2",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **Hosts with malicious URLs according to VirusTotal**
    
    **example.com**
    
    URL | Detections | Date
    --- | --- | ---
    http://example.com/login/ | 7/94 | 2026-12-25 06:10:33
    

**Good to know**: `7/94` means that 7 antiviruses out of 94 detect the URL. One or two detections are often false positives.

### VirusTotal - Malicious files check

It searches for the hashes of files. No file is sent. The unknown files are not listed.

Argument | Type | Example
--- | --- | ---
VirusTotal API key | text | `my-api-key`
List of hashes | data file | `hashes.txt`

Data file `hashes.txt`:

```
# MD5, SHA-1 or SHA-256
275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "VirusTotal - Malicious files check",
        "job_class_string": "jobs.virustotal.VirusTotalFilesJob",
        "pub_args": ["my-api-key", "hashes.txt"],
        "hour": "3",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **Malicious files according to VirusTotal**
    
    Entry | Detections | Date | Names | Details
    --- | --- | --- | --- | ---
    275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f | 62/70 | 2026-12-28 20:01:10 | EICAR-Test-File, EICAR\_Test | https://www.virustotal.com/gui/file/275a[...]

**Good to know**: This hash is the one of the [EICAR test file](https://www.eicar.org/download-anti-malware-testfile/), harmless but detected by all the antiviruses: use it for trying the job.
