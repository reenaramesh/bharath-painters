# Messenger preview alignment

Approved reference: `docs/previews/messenger-preview.html`, requested by the user.

Scope: visual alignment of the existing React Messages workspace; preserve portal navigation, real contact data, REST requests, permissions, attachments, colours and safety actions. Sample quotation cards and unimplemented preferences are not copied as fabricated data.

- Compact the list heading and move the existing new-conversation action beside it.
- Apply the reference blue, soft borders, compact conversation rows and pale sent bubbles using a dedicated scoped stylesheet.
- Add day separators and a multiline composer with Enter to send and Shift+Enter for a newline through the existing submission handler.
- Keep all existing message actions and role-dependent contact creation.
- Run frontend lint and production build. Retry browser connection for desktop/mobile inspection; report unavailable browser verification explicitly.
