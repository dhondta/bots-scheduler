# Hosts and open ports

These jobs tell what the Internet sees of your servers: open ports, software, leaks. They query databases filled by services that scan the Internet all the time. **No packet is sent to your hosts**, which also means that the results can be some days old.

Which one to choose?

- [InternetDB](#internetdb) needs no account and also gives the potential vulnerabilities: start with it.
- [Shodan](#shodan) gives the most details about each service.
- [Censys](#censys), [Netlas](#netlas) and [ZoomEye](#zoomeye) scan with their own probes, hence can find ports that the other ones miss.
- [LeakIX](#leakix) looks for misconfigured services that leak data.

See [*Available jobs*](../jobs.md) for how to add a job, and for what the arguments and the sample reports mean.

## Censys

[Censys](https://platform.censys.io/) scans the whole Internet and collects the public certificates.

!!! warning "Personal access token required"
    
    Create an account on the [Censys Platform](https://platform.censys.io/) and a personal access token in its settings. With a paid account, also fill in the organization ID to use its credits. The API identifier and secret of the previous API do not work anymore.

### Censys - Hosts and open ports check

It looks up each IP address and lists its open ports with their protocol. Each address consumes credits, hence prefer a short list and a weekly schedule.

Argument | Type | Example
--- | --- | ---
Censys personal access token | text | `my-token`
List of IP addresses or networks | data file | `ips.txt`
Censys organization ID, for a paid account | text, optional | &nbsp;

Data file `ips.txt`:

```
# Public addresses of ACME
192.0.2.10
192.0.2.11
198.51.100.0/29
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Censys - Hosts and open ports check",
        "job_class_string": "jobs.censys.CensysHostsCheckJob",
        "pub_args": ["my-token", "ips.txt"],
        "day_of_week": "mon",
        "hour": "6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found on Censys**
    
    Entry | Ports | Country
    --- | --- | ---
    192.0.2.10 | 22/ssh, 80/http, 443/http | Belgium
    192.0.2.11 | 3389/rdp | Belgium

**Good to know**: A remote administration port, like `3389/rdp` here, should not be reachable from the whole Internet.

### Censys - Hosts enumeration from available certificates

It searches the public certificates for the hostnames of your domains, which reveals forgotten servers. This search is not available with a free account ; the [Cert Spotter](domains.md#cert-spotter) job is a free alternative.

Argument | Type | Example
--- | --- | ---
Censys personal access token | text | `my-token`
List of domain names | data file | `domains.txt`
Censys organization ID, for a paid account | text, optional | `my-organization-id`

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
        "name": "Censys - Hosts enumeration from available certificates",
        "job_class_string": "jobs.censys.CensysHostsEnumeration",
        "pub_args": ["my-token", "domains.txt", "my-organization-id"],
        "day": "1",
        "hour": "6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found from certificates via Censys**
    
    **old.example.com**
    
    Fingerprint | Issuer | Names | Expired
    --- | --- | --- | ---
    3f1c[...]9a07 | Let's Encrypt | old.example.com | True
    
    **vpn.example.com**
    
    Fingerprint | Issuer | Names | Expired
    --- | --- | --- | ---
    b2d4[...]11ce | DigiCert Inc | vpn.example.com, www.example.com | False
    

**Good to know**: The expired certificates are included: a host whose certificate has expired may still be running without maintenance.

## InternetDB

[InternetDB](https://internetdb.shodan.io/docs) is the free database of Shodan, updated weekly. It needs **no account** but is for non-commercial use only.

### InternetDB - Hosts, open ports and vulnerabilities check

It lists the open ports, hostnames and software of your IP addresses, with their potential vulnerabilities. These are then sorted by actual risk, like with the job [*Vulnerabilities - Sort by actual risk*](vulnerabilities.md#vulnerabilities-sort-by-actual-risk).

Argument | Type | Example
--- | --- | ---
List of IP addresses or networks | data file | `ips.txt`

Data file `ips.txt`:

```
# Public addresses of ACME
192.0.2.10
192.0.2.11
198.51.100.0/29
```

**Criticity**: low for a host ; from low to high for its potential vulnerabilities, see [*Vulnerabilities*](risk.md#vulnerabilities).

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "InternetDB - Hosts, open ports and vulnerabilities check",
        "job_class_string": "jobs.internetdb.InternetDBJob",
        "pub_args": ["ips.txt"],
        "day_of_week": "mon",
        "hour": "6",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Hosts found on InternetDB**
    
    Entry | Ports | Hostnames | Software | Tags | Potential vulnerabilities
    --- | --- | --- | --- | --- | ---
    192.0.2.10 | 80, 443 | www.example.com | cpe:/a:apache:http\_server:2.4.49 | eol-product | 2
    
    **Potential vulnerabilities, the riskiest first**
    
    Vulnerability | Hosts | Exploited | Probability of exploitation | Required action
    --- | --- | --- | --- | ---
    CVE-2021-41773 | 192.0.2.10 | By ransomware | 99.9% | Apply updates per vendor instructions.
    CVE-2021-44224 | 192.0.2.10 | Not known | 82.3% | &nbsp;

**Good to know**: The vulnerabilities are deduced from the versions of the software, hence some may already be fixed, e.g. by a Linux distribution that keeps the same version number. Check the installed package before worrying.

## LeakIX

[LeakIX](https://leakix.net/) searches the Internet for exposed services and for misconfigurations that leak data, e.g. a database without password or a published `.git` folder.

The content of the leaks is left out of the reports, as these are shown to all the users. It can be consulted on the website.

!!! note "API key required"
    
    Create an account on LeakIX, then an API key in its settings, for free.

### LeakIX - Hosts, exposed services and leaks check

It checks your IP addresses and networks for exposed services and leaks.

Argument | Type | Example
--- | --- | ---
LeakIX API key | text | `my-api-key`
List of IP addresses or networks | data file | `ips.txt`

Data file `ips.txt`:

```
# Public addresses of ACME
192.0.2.10
192.0.2.11
198.51.100.0/29
```

**Criticity**: low for a service ; high for a leak, unless LeakIX gives its severity.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "LeakIX - Hosts, exposed services and leaks check",
        "job_class_string": "jobs.leakix.LeakIXHostsJob",
        "pub_args": ["my-api-key", "ips.txt"],
        "hour": "7",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found on LeakIX**
    
    **192.0.2.11**
    
    *Leaks*:
    
    Host | IP | Port | Source | Severity | Rows | Files | Last seen
    --- | --- | --- | --- | --- | --- | --- | ---
    192.0.2.11 | 192.0.2.11 | 9200 | ElasticSearchOpenPlugin | critical | 15200 | 0 | 2026-12-21
    
    *Services*:
    
    Host | IP | Port | Protocol | Software | Last seen
    --- | --- | --- | --- | --- | ---
    192.0.2.11 | 192.0.2.11 | 9200 | http | Elasticsearch 7.10.2 | 2026-12-20
    

**Good to know**: `Rows` and `Files` tell how much data can be read by anyone. A leak must be handled at once: close the access first, then investigate.

### LeakIX - Domains, exposed services and leaks check

It does the same for your domains, with their subdomains. It also finds the hosts that you do not know, e.g. at a cloud provider.

Argument | Type | Example
--- | --- | ---
LeakIX API key | text | `my-api-key`
List of domain names | data file | `domains.txt`

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
```

**Criticity**: low for a service ; high for a leak, unless LeakIX gives its severity.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "LeakIX - Domains, exposed services and leaks check",
        "job_class_string": "jobs.leakix.LeakIXDomainsJob",
        "pub_args": ["my-api-key", "domains.txt"],
        "hour": "7",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Domains found on LeakIX**
    
    **example.com**
    
    *Leaks*:
    
    Host | IP | Port | Source | Severity | Rows | Files | Last seen
    --- | --- | --- | --- | --- | --- | --- | ---
    dev.example.com | 203.0.113.7 | 443 | GitConfigHttpPlugin | high | 0 | 1 | 2026-12-18
    

**Good to know**: Here, the `.git` folder of a development website is published: its source code, and maybe passwords, can be downloaded.

### LeakIX - Subdomains enumeration

It lists the known subdomains of your domains.

Argument | Type | Example
--- | --- | ---
LeakIX API key | text | `my-api-key`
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
        "name": "LeakIX - Subdomains enumeration",
        "job_class_string": "jobs.leakix.LeakIXSubdomainsJob",
        "pub_args": ["my-api-key", "domains.txt"],
        "day_of_week": "tue",
        "hour": "6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Subdomains found on LeakIX**
    
    **example.com**
    
    Subdomain | Addresses | Last seen
    --- | --- | ---
    dev.example.com | 1 | 2026-12-18
    www.example.com | 2 | 2026-12-27
    

## Netlas

[Netlas](https://netlas.io/) scans the Internet for services and websites. The API key is **optional**. The free accounts are limited to 50 requests per day, for non-commercial use only.

### Netlas - Hosts and open ports check

It lists the open ports and the software of your hosts. The list holds IP addresses and domain names, but no networks.

Argument | Type | Example
--- | --- | ---
List of IP addresses and domain names | data file | `hosts.txt`
Netlas API key | text, optional | &nbsp;

Data file `hosts.txt`:

```
# Main servers
192.0.2.10
www.example.com
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Netlas - Hosts and open ports check",
        "job_class_string": "jobs.netlas.NetlasHostsCheckJob",
        "pub_args": ["hosts.txt"],
        "day_of_week": "wed",
        "hour": "6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found on Netlas**
    
    Entry | Ports | Software | Organization | Hostnames
    --- | --- | --- | --- | ---
    192.0.2.10 | 25/smtp, 443/https | Postfix, nginx | ACME | mail.example.com
    
    **Could not be checked**
    
    Entry | Reason
    --- | ---
    www.example.com | Request was throttled (429)

**Good to know**: *Could not be checked* shows here that the daily limit was reached: use a shorter list or an API key.

## Shodan

[Shodan](https://www.shodan.io/) is the best-known search engine for connected devices.

!!! warning "API key required"
    
    The API key is displayed on the page of your [account](https://account.shodan.io/). Searching requires a membership or a subscription.

### Shodan - Hosts and open services check

It lists the services of your IP addresses and networks, of any size, with their product, version and [CPE](https://nvd.nist.gov/products/cpe). Each entry consumes a query credit, hence a network costs less than its addresses one by one.

Argument | Type | Example
--- | --- | ---
Shodan API key | text | `my-api-key`
List of IP addresses or networks | data file | `networks.txt`

Data file `networks.txt`:

```
# Networks of ACME
192.0.2.0/24
198.51.100.0/24
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Shodan - Hosts and open services check",
        "job_class_string": "jobs.shodan.ShodanHostsCheckJob",
        "pub_args": ["my-api-key", "networks.txt"],
        "day_of_week": "mon",
        "hour": "5",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found on Shodan**
    
    **192.0.2.10**
    
    Location | Organization | ISP | Last Update | Hostnames | ASN
    --- | --- | --- | --- | --- | ---
    Brussels (BE) | ACME | Example ISP | 2026-12-27T04:11:09.123456 | www.example.com | AS64500
    
    *Services*:
    
    Port | Name | CPE
    --- | --- | ---
    tcp/80 | nginx 1.18.0 | cpe:/a:igor\_sysoev:nginx:1.18.0
    tcp/443 | nginx 1.18.0 | cpe:/a:igor\_sysoev:nginx:1.18.0
    

**Good to know**: Only the first 100 services of each entry are listed. For a big network, split it in smaller ones, e.g. `192.0.2.0/25` and `192.0.2.128/25`.

### Shodan - Subdomains enumeration

It lists the DNS records of your domains and of their subdomains. It requires a paid plan and consumes a query credit per domain.

Argument | Type | Example
--- | --- | ---
Shodan API key | text | `my-api-key`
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
        "name": "Shodan - Subdomains enumeration",
        "job_class_string": "jobs.shodan.ShodanSubdomainsJob",
        "pub_args": ["my-api-key", "domains.txt"],
        "day": "1",
        "hour": "5",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Subdomains found on Shodan**
    
    **example.com**
    
    Host | Type | Value | Last seen
    --- | --- | --- | ---
    example.com | MX | mail.example.com | 2026-12-20
    vpn.example.com | A | 192.0.2.11 | 2026-12-24
    

## ZoomEye

[ZoomEye](https://www.zoomeye.ai/) is another search engine for connected devices.

!!! note "API key required"
    
    The API key is displayed on your [profile page](https://www.zoomeye.ai/profile). The results consume points.

### ZoomEye - Hosts and open ports check

It lists the open ports and the software of your IP addresses and networks. At most 100 services are read per address.

Argument | Type | Example
--- | --- | ---
ZoomEye API key | text | `my-api-key`
List of IP addresses or networks | data file | `ips.txt`

Data file `ips.txt`:

```
# Public addresses of ACME
192.0.2.10
192.0.2.11
198.51.100.0/29
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "ZoomEye - Hosts and open ports check",
        "job_class_string": "jobs.zoomeye.ZoomEyeHostsCheckJob",
        "pub_args": ["my-api-key", "ips.txt"],
        "day_of_week": "thu",
        "hour": "6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Hosts found on ZoomEye**
    
    Entry | Ports | Software | Hostnames | Country
    --- | --- | --- | --- | ---
    192.0.2.10 | 80/http, 443/https | nginx | www.example.com | Belgium
