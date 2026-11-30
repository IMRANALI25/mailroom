# Email rules

Every issue Mailroom sends must follow these five rules. The check prints one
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
