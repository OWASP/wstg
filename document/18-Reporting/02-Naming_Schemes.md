# Vulnerability Naming Schemes

With a growing number of Information Technology (IT) assets to administer, security practitioners require more powerful tools to perform automated, large-scale analysis. Automation allows you to focus on more creative and intellectually challenging problems. Unfortunately, getting vulnerability assessment tools, antivirus software, and intrusion detection systems to communicate is difficult. These technical complications require a standardized way to identify each software flaw, vulnerability, or configuration issue. Without this interoperability, security assessments can suffer from inconsistent results, confusing reports, and extra correlation effort, wasting time and resources.

A naming scheme is a systematic methodology for identifying vulnerabilities to support clear identification and information sharing. Naming schemes achieve this goal by defining a unique, structured, and machine-readable name for each vulnerability. Several schemes support this effort. The most common are:

- Common Platform Enumeration (CPE)
- Software Identification (SWID) Tag
- Package URL (PURL)

## Software Identification Tag

Software Identification (SWID) Tag is an International Organization for Standardization (ISO) standard defined by ISO/IEC 19770-2:2015. SWID tags clearly identify software as part of a comprehensive software asset management lifecycle. The National Institute of Standards and Technology (NIST) recommends this schema as the primary identification format for developed or installed software. You can generate other schemas from SWID, such as the CPE format used by the National Vulnerability Database (NVD), but you cannot perform the reverse conversion.

Each SWID tag uses a standardized Extensible Markup Language (XML) format. A SWID tag consists of three groups of elements. The first block consists of seven predefined elements required for a valid tag. An optional second block provides 30 predefined elements that the tag creator can use to add detailed information. Finally, the `Extended` group of elements allows the tag creator to define custom elements needed to describe the software accurately. This high level of granularity allows SWID to describe both a software product and its specific status in the software lifecycle.

### Examples

- ACME Roadrunner Service Pack 1 patch created by the ACME Corporation for the installed product identified with the `@tagId` value `com.acme.rms-ce-v4-1-5-0`:

```xml
<SoftwareIdentity
                  xmlns="http://standards.iso.org/iso/19770/-2/2015/schema.xsd"
                  name="ACME Roadrunner Service Pack 1"
                  tagId="com.acme.rms-ce-sp1-v1-0-0"
                  patch="true"
                  version="1.0.0">
  <Entity
          name="The ACME Corporation"
          regid="acme.com"
          role="tagCreator softwareCreator"/>
  <Link
        rel="patches"
        href="swid:com.acme.rms-ce-v4-1-5-0"/>
</SoftwareIdentity>
```

- Red Hat Enterprise Linux version 8 for x86-64 architecture:

```xml
<SoftwareIdentity
                  xmlns="http://standards.iso.org/iso/19770/-2/2015/schema.xsd"
                  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                  xsi:schemaLocation="http://standards.iso.org/iso/19770/-2/2015/schema.xsd http://standards.iso.org/iso/19770/-2/2015-current/schema.xsd"
                  xml:lang="en-US"
                  name="Red Hat Enterprise Linux"
                  tagId="com.redhat.RHEL-8-x86_64"
                  tagVersion="1"
                  version="8"
                  versionScheme="multipartnumeric"
                  media="(OS:linux)"/>
```

## Common Platform Enumeration

Common Platform Enumeration (CPE) is a structured naming scheme for IT systems, software, and packages maintained by NVD. Security tools commonly use CPE alongside Common Vulnerabilities and Exposures (CVE) identifiers (for example, `CVE-2021-44228`). NVD uses CPE to record which products and versions a CVE applies to, and security solutions widely adopt it. For packages in software ecosystems, PURL is often a better fit (see [Package URL](#package-url)).

NVD maintains CPE as a dictionary of registered values. You can express each CPE identifier as a well-formatted name or as a URL. Each value must follow this structure:

```abnf
cpe-name = "cpe:/" component-list
component-list = part ":" vendor ":" product ":" version ":" update ":" edition ":" lang
component-list = part ":" vendor ":" product ":" version ":" update ":" edition
component-list = part ":" vendor ":" product ":" version ":" update
component-list = part ":" vendor ":" product ":" version
component-list = part ":" vendor ":" product
component-list = part ":" vendor
component-list = part
component-list = empty
part = "h" / "o" / "a"
vendor = string
product = string
version = string
update = string
edition = string
lang = LANGTAG / empty
string = *( unreserved / pct-encoded )
empty = ""
unreserved = ALPHA / DIGIT / "-" / "." / "_" / "~"
pct-encoded = "%" HEXDIG HEXDIG
ALPHA = %x41-5a / %x61-7a ; A-Z or a-z
DIGIT = %x30-39 ; 0-9
HEXDIG = DIGIT / "a" / "b" / "c" / "d" / "e" / "f"
LANGTAG = cf. [RFC5646]
```

### Examples

The grammar above is the URI binding from CPE 2.2. CPE 2.3 keeps it for compatibility, but adds a formatted string binding with four more attributes, which is the form NVD uses today:

`cpe:2.3:part:vendor:product:version:update:edition:language:sw_edition:target_sw:target_hw:other`

An `*` means any value and a `-` means not applicable.

- Apache Log4j 2.14.1: `wfn:[part="a",vendor="apache",product="log4j",version="2\.14\.1"]`, which binds to the formatted string `cpe:2.3:a:apache:log4j:2.14.1:*:*:*:*:*:*:*` and the URI `cpe:/a:apache:log4j:2.14.1`.
- OpenSSL 3.0.7: `cpe:2.3:a:openssl:openssl:3.0.7:*:*:*:*:*:*:*`.

## Package URL

Package URL (PURL) standardizes how software package metadata is represented so that tools can locate packages universally, regardless of the vendor, project, or ecosystem.

A PURL is a valid RFC 3986 ASCII URL composed of seven elements. A specific delimiter separates each element so software can parse it easily.

`scheme:type/namespace/name@version?qualifiers#subpath`

The definition for each component is:

- Scheme (required): URL scheme with the constant value `pkg`.
- Type (required): package type or package protocol, such as Maven, npm, NuGet, Gem, or PyPI.
- Namespace (optional): type-specific package prefix, such as an owner name or group ID.
- Name (required): name of the package.
- Version (optional): package version.
- Qualifiers (optional): extra qualifying data for a package, such as an operating system, architecture, or distribution.
- Subpath (optional): extra subpath within a package, relative to the package root.

### Examples

- The curl tool, packaged as a `.deb` package for Debian 12 (bookworm) on the amd64 architecture: `pkg:deb/debian/curl@7.88.1-10?arch=amd64&distro=bookworm`
- Docker image of Apache Cassandra identified by the SHA-256 hash `244fd47e07d1004f0aed9c`: `pkg:docker/cassandra@sha256:244fd47e07d1004f0aed9c`
- Django 5.0.4 from PyPI: `pkg:pypi/django@5.0.4`
- The npm package `@angular/core` version 17.3.0, where the `@` of the scope is percent-encoded in the namespace: `pkg:npm/%40angular/core@17.3.0`

## Recommended Uses

| Use | Recommendation |
|---|---|
| Client or Server Application | CPE or SWID |
| Container | PURL or SWID |
| Firmware | CPE or SWID |
| Library or Framework (package) | PURL |
| Library or Framework (non-package) | SWID |
| Operating System | CPE or SWID |
| Operating System Package | PURL or SWID |

> Note: CPE remains the scheme NVD uses to match vulnerabilities to products, so it is the practical choice when findings need to be correlated with CVE data. SWID is more commonly seen in software asset management, and adoption outside that area is limited.

## References

- [NISTIR 8060 - Guidelines for the Creation of Interoperable Software Identification (SWID) Tags (PDF)](https://nvlpubs.nist.gov/nistpubs/ir/2016/NIST.IR.8060.pdf)
- [NISTIR 8085 (Draft) - Forming Common Platform Enumeration (CPE) Names from Software Identification (SWID) Tags](https://csrc.nist.gov/pubs/ir/8085/ipd)
- [ISO/IEC 19770-2:2015 - Information technology - Software asset management - Part 2: Software identification tag](https://www.iso.org/standard/65666.html)
- [Official Common Platform Enumeration (CPE) Dictionary](https://nvd.nist.gov/products/cpe)
- [Common Platform Enumeration: Naming Specification Version 2.3](https://csrc.nist.gov/pubs/ir/7695/final)
- [Common Platform Enumeration: Dictionary Specification Version 2.3](https://csrc.nist.gov/pubs/ir/7697/final)
- [PURL Specification](https://github.com/package-url/purl-spec)

### Known Implementations

- [packageurl-go](https://github.com/package-url/packageurl-go)
- [packageurl-dotnet](https://github.com/package-url/packageurl-dotnet)
- [packageurl-java](https://github.com/package-url/packageurl-java)
- [packageurl-python](https://github.com/package-url/packageurl-python)
- [packageurl-rust](https://github.com/package-url/packageurl.rs)
- [packageurl-js](https://github.com/package-url/packageurl-js)
