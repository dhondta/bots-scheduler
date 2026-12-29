# Domains and subdomains

These jobs watch your domain names: which hosts exist, which certificates were issued, when they expire and who registered something similar.

For listing your subdomains, several jobs exist because no source knows them all. [Cert Spotter](#cert-spotter) is free ; [DNSDB](#dnsdb), [SecurityTrails](#securitytrails), [LeakIX](hosts.md#leakix), [Shodan](hosts.md#shodan) and [Censys](hosts.md#censys) complete it.

See [*Available jobs*](../jobs.md) for how to add a job, and for what the arguments and the sample reports mean.

## Cert Spotter

[Cert Spotter](https://sslmate.com/certspotter/) reads the logs of [Certificate Transparency](https://certificate.transparency.dev/), where the certification authorities publish the certificates that they issue.

The API key is **optional**. Without it, the service only allows 10 requests per minute and 100 per hour.

### Cert Spotter - New certificates check

It lists the certificates issued during the last days for your domains and their subdomains. A certificate that nobody asked for can mean that someone took control of a host or of the DNS zone.

Argument | Type | Example
--- | --- | ---
List of domain names | data file | `domains.txt`
Number of days | number, from 1 to 90 | `1`
Cert Spotter API key | text, optional | &nbsp;

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Cert Spotter - New certificates check",
        "job_class_string": "jobs.certspotter.CertSpotterCertificatesJob",
        "pub_args": ["domains.txt", 1],
        "hour": "8",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **New certificates found by Cert Spotter**
    
    **example.com**
    
    Names | Issuer | Not before | Not after | Revoked
    --- | --- | --- | --- | ---
    shop.example.com | Let's Encrypt | 2026-12-28T10:02:11Z | 2027-03-28T10:02:10Z | No
    

**Good to know**: Set the number of days according to the schedule: 1 for a daily job, 7 for a weekly one.

### Cert Spotter - Hosts enumeration from certificates

It lists the hostnames contained in the unexpired certificates of your domains.

Argument | Type | Example
--- | --- | ---
List of domain names | data file | `domains.txt`
Cert Spotter API key | text, optional | &nbsp;

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Cert Spotter - Hosts enumeration from certificates",
        "job_class_string": "jobs.certspotter.CertSpotterHostsJob",
        "pub_args": ["domains.txt"],
        "day_of_week": "mon",
        "hour": "8",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Hosts found from certificates via Cert Spotter**
    
    **example.com**
    
    - `*.example.com`
    - `example.com`
    - `vpn.example.com`
    - `www.example.com`
    

**Good to know**: A host with only a wildcard certificate (`*.example.com`) does not appear by its own name.

## DNSDB

[DNSDB](https://docs.domaintools.com/api/dnsdb/) records the DNS answers seen on the Internet for years, hence also the records that do not exist anymore.

Each entry of the list consumes a query and is limited to 1000 records ; the report tells when there are more.

!!! note "API key required"
    
    These jobs require an API key from DomainTools.

### DNSDB - Subdomains enumeration

It lists the names of your domains that were seen during the last days, with their types of records.

Argument | Type | Example
--- | --- | ---
DNSDB API key | text | `my-api-key`
List of domain names | data file | `domains.txt`
Seen within this number of days | number, from 1 to 365 | `30`

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "DNSDB - Subdomains enumeration",
        "job_class_string": "jobs.dnsdb.DNSDBSubdomainsJob",
        "pub_args": ["my-api-key", "domains.txt", 30],
        "day": "1",
        "hour": "4",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found on DNSDB**
    
    **example.com**
    
    Host | Types | First seen | Last seen
    --- | --- | --- | ---
    mail.example.com | A, AAAA | 2021-01-01 | 2026-12-27
    www.example.com | A | 2020-01-01 | 2026-12-28
    

### DNSDB - Names pointing to addresses

It does the reverse: it lists the names that pointed to your IP addresses or networks, of any size. It finds the forgotten names and those that somebody else pointed to your servers.

Argument | Type | Example
--- | --- | ---
DNSDB API key | text | `my-api-key`
List of IP addresses or networks | data file | `networks.txt`
Seen within this number of days | number, from 1 to 365 | `30`

Data file `networks.txt`:

```
192.0.2.0/24
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "DNSDB - Names pointing to addresses",
        "job_class_string": "jobs.dnsdb.DNSDBAddressesJob",
        "pub_args": ["my-api-key", "networks.txt", 30],
        "day": "1",
        "hour": "4",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Names found on DNSDB**
    
    **192.0.2.0/24**
    
    Host | Types | First seen | Last seen
    --- | --- | --- | ---
    old-project.example.net | A | 2017-01-01 | 2026-12-21
    www.example.com | A | 2020-01-01 | 2026-12-28
    

**Good to know**: If you do not know `old-project.example.net`, ask its owner to remove the record, or reuse of the address could give them your traffic.

## Domains

These jobs need **no account**. They only query the registries ([RDAP](https://www.icann.org/rdap), the successor of Whois) and the DNS servers.

### Domains - Expiration check

It checks when your domains expire. An expired domain takes down the website and the emails, and somebody else can register it.

Argument | Type | Example
--- | --- | ---
List of domain names | data file | `domains.txt`
Number of days | number, from 1 to 90 | `30`

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
example.be
```

**Criticity**: high.

**Notification**: only when a domain has expired or expires within the given number of days.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Domains - Expiration check",
        "job_class_string": "jobs.domains.DomainExpirationJob",
        "pub_args": ["domains.txt", 30],
        "hour": "9",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Expiration of the domains**
    
    Domain | Expiration | Days left | Problem
    --- | --- | --- | ---
    example.org | 2027-01-12 | 14 | Expires soon
    example.com | 2027-08-13 | 226 | &nbsp;
    
    **Could not be checked**
    
    Entry | Reason
    --- | ---
    example.be | not registered, or its registry does not provide this information

**Good to know**: Some registries do not provide the date, e.g. those of `.be` and `.eu`: check these domains at your registrar.

### Domains - Email spoofing protection check

It checks the DNS records that prevent others from sending emails in your name:

- **SPF** lists the servers that are allowed to send emails for the domain ;
- **DMARC** tells the receivers what to do with the other ones.

Domains that do not send emails need them too, as they can also be used for phishing.

Argument | Type | Example
--- | --- | ---
List of domain names | data file | `domains.txt`

Data file `domains.txt`:

```
example.com
example.org
example.net
```

**Criticity**: medium.

**Notification**: only when there is a problem.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Domains - Email spoofing protection check",
        "job_class_string": "jobs.domains.EmailProtectionJob",
        "pub_args": ["domains.txt"],
        "day_of_week": "mon",
        "hour": "9",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Protection of the domains against email spoofing**
    
    Entry | Mail servers | SPF | DMARC | Problems
    --- | --- | --- | --- | ---
    example.com | &nbsp; | v=spf1 -all | v=DMARC1;p=reject;sp=reject;adkim=s;aspf=s | &nbsp;
    example.org | mail.example.org | v=spf1 mx ~all | v=DMARC1; p=none | DMARC does not block the spoofed emails
    example.net | &nbsp; | &nbsp; | &nbsp; | no SPF record, no DMARC record

For a domain that never sends emails, these two records are enough:

```
example.net.         TXT  "v=spf1 -all"
_dmarc.example.net.  TXT  "v=DMARC1; p=reject"
```

Give the registered domains, e.g. `example.com`: a subdomain can rely on the DMARC record of its parent domain, which is not checked.

## Lookalike domains

This job relies on [dnstwist](https://github.com/elceef/dnstwist) and needs **no account**. It only makes DNS lookups.

### Lookalike domains - Registered domains check

It makes the variants of your domains (typos, similar characters, other extensions, ...) and lists those that are registered. These are often used for phishing.

Argument | Type | Example
--- | --- | ---
List of domain names | data file | `domains.txt`

Data file `domains.txt`:

```
example.com
```

**Criticity**: medium.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Lookalike domains - Registered domains check",
        "job_class_string": "jobs.lookalike.LookalikeDomainsJob",
        "pub_args": ["domains.txt"],
        "day_of_week": "sun",
        "hour": "2",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Registered lookalike domains**
    
    **example.com**
    
    Domain | Algorithm | Addresses | Mail servers | Name servers
    --- | --- | --- | --- | ---
    examp1e.com | homoglyph | 203.0.113.20 | mail.examp1e.com | ns1.example.net
    exmaple.com | transposition | 203.0.113.80 | &nbsp; | ns1.example.net
    

**Good to know**: A lookalike with **mail servers** deserves attention first, as it can send and receive emails. It makes thousands of lookups per domain, which can take several minutes: schedule it at night. A short name has many legitimate neighbours.

## SecurityTrails

[SecurityTrails](https://securitytrails.com/) collects the DNS and Whois data, with their history.

!!! note "API key required"
    
    Create an account, then an API key. The number of requests per month is limited.

### SecurityTrails - Subdomains enumeration

It lists the known subdomains of your domains. For the domains with many subdomains, the service only gives some of them.

Argument | Type | Example
--- | --- | ---
SecurityTrails API key | text | `my-api-key`
List of domain names | data file | `domains.txt`

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "SecurityTrails - Subdomains enumeration",
        "job_class_string": "jobs.securitytrails.SecurityTrailsSubdomainsJob",
        "pub_args": ["my-api-key", "domains.txt"],
        "day": "1",
        "hour": "3",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Subdomains found on SecurityTrails**
    
    **example.com**
    
    - `dev.example.com`
    - `mail.example.com`
    - `www.example.com`
    

### SecurityTrails - Current and past addresses of hosts

It lists the IPv4 addresses that your hosts have, or had. If a website was put behind a protection (CDN, firewall, ...), its former address may still answer, which bypasses this protection.

Argument | Type | Example
--- | --- | ---
SecurityTrails API key | text | `my-api-key`
List of host names | data file | `websites.txt`

Data file `websites.txt`:

```
www.example.com
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "SecurityTrails - Current and past addresses of hosts",
        "job_class_string": "jobs.securitytrails.SecurityTrailsAddressesJob",
        "pub_args": ["my-api-key", "websites.txt"],
        "day": "1",
        "hour": "3",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Addresses found on SecurityTrails**
    
    **www.example.com**
    
    IP | First seen | Last seen | Organizations
    --- | --- | --- | ---
    203.0.113.50 | 2024-05-02 | 2026-12-28 | Example CDN
    192.0.2.10 | 2019-01-10 | 2024-05-01 | ACME
    

**Good to know**: Here, check that `192.0.2.10` only accepts the connections coming from the CDN.
