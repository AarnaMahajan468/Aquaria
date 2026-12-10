# Aquaria data handling

## What the application does

- Stores preferences with Qt QSettings: names, palette, personality, selected model,
  reply mode, reminder interval, reminder/notification toggles and setup completion.
- Holds visible messages, a draft, recent model context, unread counts and goal text in process memory.
- Makes HTTP requests only to `http://127.0.0.1:11434/api/tags` and `/api/chat` in normal operation.
  The first endpoint returns model metadata. The second receives the current prompt, system
  instructions (including chosen names) and bounded recent conversation context.
- Does not write chat logs, call analytics services, capture screen/browser activity or use accounts.
- Makes no model downloads and does not automatically contact a cloud service.
- Rejects redirects, known cloud model names, remote model records and non-GGUF model metadata.

Checking localhost/model metadata is not proof of what an independently configured Ollama server
does. A proxy or modified server could misreport metadata. Use trusted local software.

## Strengthening local-only operation

Ollama documents local-only mode using the `OLLAMA_NO_CLOUD=1` environment variable.
On Windows, set it in your user environment and fully quit/restart Ollama so **the server** inherits it.
Setting it only for Aquaria does not change an already running Ollama server.

Reference: https://docs.ollama.com/faq

After installing the runtime/model, disconnect networking and check an AI conversation.
For a network inspection, include both Aquaria and Ollama and observe requests during a representative
session. Initial downloads, runtime updates and other applications can produce separate traffic.

## Clearing and removing data

- **Clear conversation** cancels the active client request and clears its pending text, recent context,
  visible transcript, draft and unread count. It does not delete model files or command an external
  server to erase memory. Aborting an HTTP request may not immediately stop server-side generation.
- Normal quit clears the application's history and exits. Python/Qt memory is not securely wiped.
- The preference location is shown in **Settings → Privacy**. On Windows, QSettings typically uses
  `HKEY_CURRENT_USER\Software\Aquaria\Aquaria`; remove that application's key after closing Aquaria
  if you want to remove its preferences. Do not delete unrelated registry keys.
- Notifications show only generic text; the OS can retain those notifications.
- The optional evaluation CLI deliberately saves synthetic questions/answers to a user-named CSV.
  Delete that CSV separately. It is not connected to the desktop chat.

## Limits

Preferences are not encrypted by this application. Operating-system swap, crash dumps, backups,
malware, shared accounts and Ollama's own operation are outside the application's guarantees.
No absolute confidentiality, secure-erasure or security-audit claim is made.

The character is fictional, its reactions are rules, and the model may produce incorrect or
inappropriate responses. It is not a therapist or a substitute for professional support.

## Checks performed and remaining

Automated tests verify that clearing removes application context and that test chat contents do not
appear in saved preferences. Loopback mock-server tests check redirects, cloud/remote metadata,
request errors and cancellation. These are implementation checks, not an independent security audit.

A real Ollama network inspection on Windows and review of the actual installed runtime remain
necessary before making stronger public privacy claims. See TEST_RESULTS.md.
