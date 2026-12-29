# Leaks and exposed people

These jobs search the data breaches for your accounts, passwords and documents.

!!! warning "Personal data"
    
    The reports are shown to all the users. The passwords and the content of the leaked documents are left out, but the names and email addresses are not. Only check the accounts that you are responsible for.

See [*Available jobs*](../jobs.md) for how to add a job, and for what the arguments and the sample reports mean.

## DeHashed

[DeHashed](https://dehashed.com/) is a search engine for leaked accounts.

!!! warning "API key required"
    
    This job requires a paid API key.

### DeHashed - Leaked accounts of domains check

It searches for the leaked accounts of your domains, up to 1000 per domain. The report tells whether a password or its hash was leaked but does not show it.

Argument | Type | Example
--- | --- | ---
DeHashed API key | text | `my-api-key`
List of domain names | data file | `domains.txt`

Data file `domains.txt`:

```
# Domains of ACME
example.com
example.org
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "DeHashed - Leaked accounts of domains check",
        "job_class_string": "jobs.dehashed.DeHashedDomainsJob",
        "pub_args": ["my-api-key", "domains.txt"],
        "day_of_week": "mon",
        "hour": "10",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Leaked accounts found on DeHashed**
    
    **example.com**
    
    Email | Username | Password | Source
    --- | --- | --- | ---
    john.doe@example.com | jdoe | Leaked | Example Forum
    jane.roe@example.com | &nbsp; | Hash leaked | Example Shop
    

**Good to know**: Ask these people to change the password everywhere they used it.

## Have I Been Pwned?

[Have I Been Pwned?](https://haveibeenpwned.com/) lists the known data breaches. Three of these four jobs need **no account**.

### Have I Been Pwned? - Breached domains check

It lists the known breaches **of the websites** whose domains are given, e.g. those that your organization uses. For an email address, only its domain is used. For knowing whether an address itself was leaked, see [*Breached accounts check*](#have-i-been-pwned-breached-accounts-check).

Argument | Type | Example
--- | --- | ---
List of emails and/or domains | data file | `suppliers.txt`

Data file `suppliers.txt`:

```
# Websites that we use
adobe.com
john.doe@example.com
```

**Criticity**: medium.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Have I Been Pwned? - Breached domains check",
        "job_class_string": "jobs.haveibeenpwned.HaveIBeenPwnedJob",
        "pub_args": ["suppliers.txt"],
        "day_of_week": "mon",
        "hour": "10",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Breaches found on HaveIBeenPwned?**
    
    Entry | Breach | Description | Breach date | Date added to HIBP | Compromised accounts | Compromised data | Flags
    --- | --- | --- | --- | --- | --- | --- | ---
    adobe.com | Adobe | In October 2013, 153 million Adobe accounts were breached [...] | 2013-10-04 | 2013-12-04 | 152445165 | Email addresses, Password hints, Passwords, Usernames | Verified

### Have I Been Pwned? - Pwned passwords check

It tells which passwords of a list were already leaked, hence are tried first by the attackers. Use it for the default passwords, those of the shared accounts, or a list of candidates.

Argument | Type | Example
--- | --- | ---
List of passwords | data file | `passwords.txt`

Data file `passwords.txt`:

```
# Candidates for the guest Wi-Fi
password1
iloveyou
Av3ryl0ng4nds3cur3p4ssw0rd!
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Have I Been Pwned? - Pwned passwords check",
        "job_class_string": "jobs.haveibeenpwned.PwnedPasswordsJob",
        "pub_args": ["passwords.txt"],
        "day": "1",
        "hour": "10",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **Pwned passwords found on HaveIBeenPwned?**
    
    - `password1`
    - `iloveyou`

!!! danger "The passwords are readable"
    
    The data file is stored in clear text on the server, and the pwned passwords are written in the report. Do not use real passwords in use if the server is shared.

!!! note "k-Anonymity"
    
    This [service](https://haveibeenpwned.com/API/v3#PwnedPasswords) uses [k-anonymity](https://www.troyhunt.com/ive-just-launched-pwned-passwords-version-2/): only the first 5 characters of the SHA-1 hash of each password are sent.

### Have I Been Pwned? - New breaches

It lists the breaches of **any website** added during the last days. It needs no data file.

Argument | Type | Example
--- | --- | ---
Number of days | number, from 1 to 90 | `1`

**Criticity**: info ; critical if the breach concerns one of [your domains](../server.md#organization).

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Have I Been Pwned? - New breaches",
        "job_class_string": "jobs.haveibeenpwned.NewBreachesJob",
        "pub_args": [1],
        "hour": "8",
        "minute": "30"
    }
    ```

??? example "Sample report"
    
    **New breaches on HaveIBeenPwned?**
    
    Breach | Domain | Breach date | Added | Accounts | Compromised data | Description
    --- | --- | --- | --- | --- | --- | ---
    Example Shop | shop.example | 2026-12-15 | 2026-12-28 | 327296 | Email addresses, Names, Passwords | In December 2026, the online store Example Shop suffered a data breach [...]

### Have I Been Pwned? - Breached accounts check

It searches for the breaches and the pastes that contain given email addresses. It requires a paid [API key](https://haveibeenpwned.com/API/Key) and takes 12 seconds per address, as the cheapest subscription only allows 10 requests per minute.

Argument | Type | Example
--- | --- | ---
Have I Been Pwned API key | text | `my-api-key`
List of emails | data file | `emails.txt`

Data file `emails.txt`:

```
# Exposed people
john.doe@example.com
jane.roe@example.com
```

**Criticity**: high.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Have I Been Pwned? - Breached accounts check",
        "job_class_string": "jobs.haveibeenpwned.PwnedAccountsJob",
        "pub_args": ["my-api-key", "emails.txt"],
        "day_of_week": "sat",
        "hour": "1",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Breached accounts found on HaveIBeenPwned?**
    
    **john.doe@example.com**
    
    *Breaches*:
    
    Breach | Breach date | Compromised data
    --- | --- | ---
    Adobe | 2013-10-04 | Email addresses, Password hints, Passwords, Usernames
    
    *Pastes*:
    
    Source | Id | Title | Date
    --- | --- | --- | ---
    Pastebin | 8Q0BvKD8 | syslog | 2014-03-04T19:14:54Z
    

**Good to know**: For instance, 300 addresses take one hour.

## Hunter

[Hunter](https://hunter.io/) collects the professional email addresses published on the web.

!!! note "API key required"
    
    The API key is free with an account, but the free accounts can only get 10 addresses per domain. The searches consume credits.

### Hunter - Public email addresses of domains

It lists the public email addresses of your domains, with the pages where these were found. These people are the first targets of phishing.

Argument | Type | Example
--- | --- | ---
Hunter API key | text | `my-api-key`
List of domain names | data file | `domains.txt`
Maximum number of addresses per domain | number, from 10 to 500 | `10`

Data file `domains.txt`:

```
example.com
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Hunter - Public email addresses of domains",
        "job_class_string": "jobs.hunter.HunterEmailsJob",
        "pub_args": ["my-api-key", "domains.txt", 10],
        "day": "1",
        "hour": "11",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Email addresses found by Hunter**
    
    **example.com**
    
    Email | Name | Position | Type | Confidence | Sources
    --- | --- | --- | --- | --- | ---
    john.doe@example.com | John Doe | CFO | personal | 97% | https://www.example.com/team
    info@example.com | &nbsp; | &nbsp; | generic | 91% | https://www.example.com/contact
    

**Good to know**: The message *only the first 10 addresses are listed* means that the domain has at least as many addresses as the maximum: increase it with a paid account.

## Intelligence X

[Intelligence X](https://intelx.io/) archives leaks, pastes and the darknet.

Each search is limited to 100 results ; the report tells when there may be more. The content of the documents is left out of the reports and can be consulted on the website.

!!! note "API key required"
    
    The API key is displayed in the *Developer* tab of your [account](https://intelx.io/account?tab=developer). What can be searched depends on its license.

### Intelligence X - New leaks and pastes check

It searches for the documents of the last days that mention your email addresses, domains, URLs or IP addresses. General words, e.g. the name of a company, are not supported.

Argument | Type | Example
--- | --- | ---
Intelligence X API key | text | `my-api-key`
List of terms | data file | `terms.txt`
Number of days | number, from 1 to 90 | `1`

Data file `terms.txt`:

```
example.com
john.doe@example.com
192.0.2.10
```

**Criticity**: medium.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Intelligence X - New leaks and pastes check",
        "job_class_string": "jobs.intelx.IntelXDocumentsJob",
        "pub_args": ["my-api-key", "terms.txt", 1],
        "hour": "8",
        "minute": "45"
    }
    ```

??? example "Sample report"
    
    **New documents found on Intelligence X**
    
    **example.com**
    
    Name | Date | Category | Link
    --- | --- | --- | ---
    combo\_2026.txt | 2026-12-28 | leaks.public.general | https://intelx.io/?did=00000000-1111-2222-3333-444444444444
    

### Intelligence X - Email addresses and hosts of domains

It lists the email addresses and the hosts of your domains that appear in the archives.

Argument | Type | Example
--- | --- | ---
Intelligence X API key | text | `my-api-key`
List of domain names | data file | `domains.txt`

Data file `domains.txt`:

```
example.com
```

**Criticity**: info.

**Notification**: when something is found.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Intelligence X - Email addresses and hosts of domains",
        "job_class_string": "jobs.intelx.IntelXPhonebookJob",
        "pub_args": ["my-api-key", "domains.txt"],
        "day": "1",
        "hour": "11",
        "minute": "15"
    }
    ```

??? example "Sample report"
    
    **Email addresses and hosts found on Intelligence X**
    
    **example.com**
    
    *Email addresses*:
    
    - `info@example.com`
    - `john.doe@example.com`
    
    *Hosts*:
    
    - `vpn.example.com`
    - `www.example.com`
    

## Disabled jobs

The following jobs still exist in the code but are **disabled**, as their services are gone:

- *Have I Been Sold - Emails check* (`jobs.haveibeensold.HaveIBeenSoldJob`): it told whether email addresses were sold to advertisers. The service was discontinued and its domain now belongs to a third party ; PyBots refuses to send email addresses to it.
- *NuclearLeaks - Breached domains check* (`jobs.nuclearleaks.NuclearLeaksJob`): it searched for breached domains, like [*Have I Been Pwned?*](#have-i-been-pwned-breached-domains-check). The website is not available anymore.
