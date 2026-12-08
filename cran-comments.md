## Update

This is a documentation and maintenance update from 0.3.0 to 0.3.1, prompted by
an rOpenSci pre-submission check. Every exported function and method now has a
runnable example, a global assignment (`<<-`) inside `dg_assess()` was replaced
by a local environment, and the DESCRIPTION URL field now lists the package
website. No user-facing behaviour changes; see NEWS.md.

## Test environments

* local macOS 26.1 (aarch64-apple-darwin20), R 4.5.2 -- `R CMD check --as-cran`
* GitHub Actions: macOS, Windows, Ubuntu (devel, release, oldrel-1)

## R CMD check results

0 errors | 0 warnings | 1 note.

```
Found the following (possibly) invalid URLs:
  URL: https://www.iso.org/standard/35736.html
  URL: https://www.iso.org/standard/35749.html
    Status: 403
    Message: Forbidden
```

These are the official ISO catalogue pages for ISO/IEC 25012 and ISO/IEC 25024,
the standards this package implements. They resolve in a browser; iso.org
returns 403 to automated requests. The same URLs were accepted with 0.2.0 and
0.3.0.

## Reverse dependencies

There are no reverse dependencies.
