# Vulnerabilities and default credentials

These jobs help to decide **what to patch first**. They need no account.

See [*Available jobs*](../jobs.md) for how to add a job, and for what the arguments and the sample reports mean.

## Vulnerabilities

Thousands of vulnerabilities are published each month but only a few are used by attackers. These jobs sort them by actual risk, the riskiest first:

1. those known to be exploited, from the [KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) catalog of the CISA, especially by ransomware groups ;
2. then by probability of exploitation within 30 days ([EPSS](https://www.first.org/epss/)) ;
3. then by severity (CVSS).

Which one to choose?

You have | Job
--- | ---
a list of CVEs, e.g. from a scanner | [*Sort by actual risk*](#vulnerabilities-sort-by-actual-risk)
a requirements file or a list of packages | [*Open source packages check*](#vulnerabilities-open-source-packages-check)
the names of your products, for being warned | [*Newly exploited in products*](#vulnerabilities-newly-exploited-in-products)
the names of your products, for an overview | [*Riskiest of products*](#vulnerabilities-riskiest-of-products)

### Vulnerabilities - Sort by actual risk

It sorts a list of CVE identifiers and gives their summary and the action recommended by the CISA. The API key of the [NVD](https://nvd.nist.gov/developers/request-an-api-key) is optional but without it, a long list takes several minutes.

Argument | Type | Example
--- | --- | ---
List of CVE identifiers | data file | `cves.txt`
NVD API key | text, optional | &nbsp;

Data file `cves.txt`:

```
# From the last scan
CVE-2024-3094
CVE-2021-44228
CVE-2023-44487
CVE-2014-0160
```

**Criticity**: medium by default ; from low to critical according to the [actual risk](risk.md#vulnerabilities).

**Notification**: only when at least one is known to be exploited.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Vulnerabilities - Sort by actual risk",
        "job_class_string": "jobs.vulnerabilities.VulnerabilitiesJob",
        "pub_args": ["cves.txt"],
        "hour": "6",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **Vulnerabilities, the riskiest first**
    
    Vulnerability | Exploited | Probability of exploitation | Severity | Summary | Required action
    --- | --- | --- | --- | --- | ---
    CVE-2021-44228 | By ransomware | 100.0% | 10.0 - Critical | Apache Log4j2 2.0-beta9 through 2.15.0 [...] | For all affected software assets [...]
    CVE-2014-0160 | Yes | 100.0% | 7.5 - High | The (1) TLS and (2) DTLS implementations in OpenSSL [...] | Apply updates [...]
    CVE-2023-44487 | Yes | 100.0% | 7.5 - High | The HTTP/2 protocol allows a denial of service [...] | Apply mitigations per vendor instructions [...]
    CVE-2024-3094 | Not known | 90.9% | 10.0 - Critical | Malicious code was discovered in the upstream tarballs of xz [...] | &nbsp;

**Good to know**: Note that the critical CVE-2024-3094 comes last: it is not known to be exploited, while those with a lower severity are.

### Vulnerabilities - Open source packages check

It searches [OSV](https://osv.dev/) for the vulnerabilities of open source packages, e.g. a requirements file or the output of `pip freeze`. Only the packages with an exact version (`name==version`) are checked.

Argument | Type | Example
--- | --- | ---
List of packages | data file | `requirements.txt`
Ecosystem, e.g. npm, Go or Maven ; PyPI by default | text, optional | &nbsp;

Data file `requirements.txt`:

```
requests==2.19.0
jinja2==2.10
tornado>=6.0
```

**Criticity**: medium by default ; from low to critical according to the [actual risk](risk.md#vulnerabilities).

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Vulnerabilities - Open source packages check",
        "job_class_string": "jobs.vulnerabilities.PackagesVulnerabilitiesJob",
        "pub_args": ["requirements.txt"],
        "hour": "6",
        "minute": "45"
    }
    ```

??? example "Sample report"
    
    **Vulnerable packages, the riskiest first**
    
    Vulnerability | Packages | Exploited | Probability of exploitation | Severity | Summary
    --- | --- | --- | --- | --- | ---
    CVE-2018-18074 | requests==2.19.0 (fixed in 2.20.0) | Not known | 6.9% | High | Insufficiently Protected Credentials in Requests
    CVE-2019-10906 | jinja2==2.10 (fixed in 2.10.1) | Not known | 3.6% | High | Jinja2 sandbox escape via string formatting
    ... | &nbsp; | &nbsp; | &nbsp; | &nbsp; | &nbsp;
    
    **Could not be checked**
    
    Entry | Reason
    --- | ---
    tornado>=6.0 | no exact version

Another ecosystem can be given as the last argument, e.g. `npm`, always with `name==version` in the list:

```
lodash==4.17.15
```

with the arguments `["packages.txt", "npm"]`. See the [list of the ecosystems](https://ossf.github.io/osv-schema/#defined-ecosystems).

### Vulnerabilities - Newly exploited in products

It lists the vulnerabilities of your products that were added to the KEV catalog during the last days, i.e. that attackers now use. An entry matches when all its words are in the name of the vendor or product.

Argument | Type | Example
--- | --- | ---
List of vendors and products | data file | `products.txt`
Number of days | number, from 1 to 365 | `1`

Data file `products.txt`:

```
# Words of the vendor and/or of the product
cisco ios
fortinet
exchange server
```

**Criticity**: critical.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Vulnerabilities - Newly exploited in products",
        "job_class_string": "jobs.vulnerabilities.NewExploitedVulnerabilitiesJob",
        "pub_args": ["products.txt", 1],
        "hour": "7",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **Newly exploited vulnerabilities**
    
    Vulnerability | Added | Vendor | Product | Used by ransomware | Summary | Required action
    --- | --- | --- | --- | --- | --- | ---
    CVE-2026-145693 | 2026-12-07 | Microsoft | Exchange Server | Not known | Microsoft Exchange Server contains an improper neutralization of input during web page generation vulnerability [...] | Apply mitigations [...]

**Good to know**: `fortinet` matches all the products of this vendor ; `cisco ios` matches *IOS* and *IOS XE* but not *ASA*. **This is the most useful daily job of this page**: what it reports should be patched at once.

### Vulnerabilities - Riskiest of products

It lists the 20 vulnerabilities of each product that are the most likely to be exploited, whatever its version, using [CVEDB](https://cvedb.shodan.io/).

Argument | Type | Example
--- | --- | ---
List of products | data file | `cpe-products.txt`

Data file `cpe-products.txt`:

```
nginx
http_server
```

**Criticity**: medium by default ; from low to critical according to the [actual risk](risk.md#vulnerabilities).

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Vulnerabilities - Riskiest of products",
        "job_class_string": "jobs.vulnerabilities.ProductsVulnerabilitiesJob",
        "pub_args": ["cpe-products.txt"],
        "day": "1",
        "hour": "6",
        "minute": "50"
    }
    ```

??? example "Sample report"
    
    **Riskiest vulnerabilities of the products**
    
    **nginx**
    
    Vulnerability | Exploited | Probability of exploitation | Severity | Summary
    --- | --- | --- | --- | ---
    CVE-2023-44487 | Yes | 100.0% | 7.5 | The HTTP/2 protocol allows a denial of service [...]
    CVE-2013-2028 | Not known | 87.5% | 7.5 | The ngx\_http\_parse\_chunked function [...] in nginx 1.3.9 through 1.4.0 [...]
    

**Good to know**: The products are named as in the [CPE dictionary](https://nvd.nist.gov/products/cpe/search), e.g. `http_server` for the Apache HTTP Server.

## Default credentials

This job gathers the public lists of [DataRecovery](https://datarecovery.com/rd/default-passwords/), [Passwords Database](https://www.passwordsdatabase.com/) and [RouterPasswords](https://www.routerpasswords.com/).

### Default credentials - Vendors check

It lists the default credentials of vendors, to check that they were changed on your devices. It does not connect to any device.

Argument | Type | Example
--- | --- | ---
List of vendors | data file | `vendors.txt`

Data file `vendors.txt`:

```
# Vendors of our network devices
zyxel
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Default credentials - Vendors check",
        "job_class_string": "jobs.defaultcredentials.DefaultCredentialsJob",
        "pub_args": ["vendors.txt"],
        "day": "1",
        "hour": "12",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Default credentials**
    
    **zyxel**
    
    Product | User | Password | Source
    --- | --- | --- | ---
    Prestige | &nbsp; | 1234 | DataRecovery, PasswordsDatabase
    Zywall | admin | 1234 | PasswordsDatabase
    ... | &nbsp; | &nbsp; | &nbsp;
