# Websites and wireless networks

These jobs check your websites and servers, and find the websites and wireless networks that imitate yours.

See [*Available jobs*](../jobs.md) for how to add a job, and for what the arguments and the sample reports mean.

## Websites

These jobs need **no account**. Contrary to the other ones, **they connect to the hosts of the list** from the scheduling server, hence they also work for internal ones.

### Websites - TLS certificates check

It checks the certificates of your servers: trusted, for the right name, not expired. A server is given as `host` or `host:port` (443 by default). It works for any service using TLS from the start of the connection, e.g. LDAPS or IMAPS.

Argument | Type | Example
--- | --- | ---
List of servers (host or host:port) | data file | `servers.txt`
Number of days | number, from 1 to 90 | `30`

Data file `servers.txt`:

```
# Servers with a certificate
www.example.com
mail.example.com:993
intranet.example.com:8443
```

**Criticity**: high.

**Notification**: only when a certificate is not trusted, has expired or expires within the given number of days.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Websites - TLS certificates check",
        "job_class_string": "jobs.websites.CertificatesJob",
        "pub_args": ["servers.txt", 30],
        "hour": "9",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **Certificates of the servers**
    
    Server | Expiration | Days left | Issuer | Problem
    --- | --- | --- | --- | ---
    mail.example.com:993 | 2027-01-08 | 10 | CN=YR2,O=Let's Encrypt,C=US | Expires soon
    www.example.com | 2027-03-01 | 62 | CN=YR2,O=Let's Encrypt,C=US | Hostname mismatch, certificate is not valid for 'www.example.com'
    
    **Could not be checked**
    
    Entry | Reason
    --- | ---
    intranet.example.com:8443 | timed out

With certificates renewed automatically, e.g. those of Let's Encrypt, use 15 days: an alert then means that the renewal does not work.

### Websites - Security headers check

It checks whether your websites send the HTTP headers that protect their visitors, are redirected to HTTPS and hide the version of their software. A website is given as a host or a URL.

Argument | Type | Example
--- | --- | ---
List of websites (host or URL) | data file | `websites.txt`

Data file `websites.txt`:

```
example.com
http://intranet.example.com/login
```

**Criticity**: low.

**Notification**: only when there is a problem.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Websites - Security headers check",
        "job_class_string": "jobs.websites.SecurityHeadersJob",
        "pub_args": ["websites.txt"],
        "day_of_week": "mon",
        "hour": "9",
        "minute": "45"
    }
    ```

??? example "Sample report"
    
    **Security headers of the websites**
    
    Entry | Page | Problems
    --- | --- | ---
    example.com | https://example.com | no Strict-Transport-Security, no Content-Security-Policy, no X-Content-Type-Options, no Referrer-Policy
    http://intranet.example.com/login | http://intranet.example.com/login | not redirected to HTTPS, discloses the version of its software (nginx/1.18.0)

For instance, this configuration of nginx adds most of them:

```nginx
server_tokens off;
add_header Strict-Transport-Security "max-age=31536000" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
```

The header `Content-Security-Policy` depends on the content of each website: see the [guide of MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP).

## PublicWWW

[PublicWWW](https://publicwww.com/) is a search engine for the source code of the websites.

!!! warning "Paid plan required"
    
    This job requires the API token of a paid plan. Each query consumes your quota.

### PublicWWW - Websites with a given source code

It lists the 100 most popular websites whose source code matches your queries. A phishing copy of your website often keeps its analytics identifier or its texts.

Argument | Type | Example
--- | --- | ---
PublicWWW API token | text | `my-token`
List of queries | data file | `queries.txt`

Data file `queries.txt`:

```
# Analytics identifier, but not on our own website
"UA-12345-1" -"Copyright ACME"
"cdn.example.com/acme.js"
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "PublicWWW - Websites with a given source code",
        "job_class_string": "jobs.publicwww.PublicWWWJob",
        "pub_args": ["my-token", "queries.txt"],
        "hour": "13",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Websites found on PublicWWW**
    
    **"UA-12345-1" -"Copyright ACME"**
    
    Website | Rank
    --- | ---
    https://acme-login.example/ | 8123456
    

**Good to know**: Each line is a [query](https://publicwww.com/docs/query-syntax/): the double quotes are for an exact match and a dash excludes a text.

## WiGLE

[WiGLE](https://wigle.net/) maps the wireless networks seen by its users.

!!! note "Account required"
    
    Use the API name and token displayed on the [account page](https://wigle.net/account), for free for non-commercial use only. The number of requests per day is limited.

### WiGLE - Wi-Fi networks with given names

It lists the access points that use your network names (SSID) and that were seen during the last days, with their encryption and location. The names must match exactly. The report lists up to 100 access points per name.

Argument | Type | Example
--- | --- | ---
WiGLE API name | text | `my-api-name`
WiGLE API token | text | `my-api-token`
List of network names (SSID) | data file | `ssids.txt`
Number of days | number, from 1 to 365 | `30`
Country code | text, optional | `BE`

Data file `ssids.txt`:

```
# Names of our Wi-Fi networks
ACME-Corp
ACME-Guest
```

**Criticity**: low.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "WiGLE - Wi-Fi networks with given names",
        "job_class_string": "jobs.wigle.WiGLENetworksJob",
        "pub_args": ["my-api-name", "my-api-token", "ssids.txt", 30, "BE"],
        "day": "1",
        "hour": "14",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Wi-Fi networks found on WiGLE**
    
    **ACME-Corp**
    
    BSSID | Encryption | Channel | Place | Coordinates | Last seen
    --- | --- | --- | --- | --- | ---
    00:00:5E:00:53:01 | wpa2 | 6 | Example Street, Brussels, BE | 50.8467, 4.3525 | 2026-12-20
    00:00:5E:00:53:99 | none | 11 | Antwerp, BE | 51.2194, 4.4025 | 2026-12-22
    

**Good to know**: Here, an access point without encryption uses the name of the company network in a city where it has no office: it could be there for catching passwords.
