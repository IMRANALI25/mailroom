# Email rules

Every issue Mailroom sends must follow these rules. The check prints one
problem per broken rule, with the line number.

1. **Subject.** There is a `Subject:` line, and it is 50 characters or fewer.
   An empty subject, or one made only of spaces, is a problem. An issue with no
   `Subject:` line at all is a problem too.
2. **Preview.** There is a `Preview:` line, and it is 90 characters or fewer.
3. **Greeting.** The body greets the reader with `Hi {{first_name}},`.
4. **One link.** The issue contains exactly one link. A markdown link like
   `[text](https://...)` counts, and so does a bare `http://` or `https://`
   address. The `{{unsubscribe_url}}` placeholder is not a link.
5. **Footer.** The last non-empty line of the body is the footer: it contains
   `Unsubscribe:`.
6. **Preview, again.** The preview must not repeat the subject. The rule
   measures an exact repeat (the preview text is the subject's text); a
   paraphrase is for the reviewer, not this check.

*(Added at step 24, v1.0.1: rule 7 — every link must be `https://`. An `http://`
link is a problem of its own, even when there is exactly one link. This rule
exists because issue-02 merged with an `http://` link: the count check passed,
and only a person noticed.)*

7. **https only.** Every link in the issue starts `https://`.
