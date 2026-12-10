---
name: ask
description: Demo skill for the harness self-test. Interviews the user with two questions, one at a time, then records the answers.
disable-model-invocation: true
---

Ask the user for their first name. Wait for the answer. Then ask for their favorite color. Wait for the answer.
After both answers, write them as two lines ("name: ..." and "color: ...") to answers.txt in the current directory, then say "done" and stop.
