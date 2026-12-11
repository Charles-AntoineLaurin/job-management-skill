# Configuration format

`memory/config.md` holds `- key: value` lines. Write it only with `config_tool.py set`, which validates keys and values and keeps what is not mentioned.

| Key | Values |
|---|---|
| `language` | free text, for example `fr` |
| `goals` | one or more of `apply-to-postings`, `reach-out`, `unsolicited`, separated by `;` |
| `field` | free text |
| `level` | `student`, `entry`, `mid`, `senior`, `other` |
| `location` | free text |
| `remote` | `yes`, `no`, `either` |
| `exclusions` | free text |
| `never_store` | free text: what must never be recorded |
| `template` | path under `memory/templates/`, or a Google Docs link |
| `tracker` | `local`, `google-sheets` |
| `drive_folder` | folder name, only for a Google Docs template |
| `job_source` | `indeed-connector`, `pasted-links` |
| `schedule` | `none`, `daily`, `weekly` |

Other skills read these keys: the field, level, location and exclusions drive the scoring of postings; `never_store` is respected by the profile interview.
