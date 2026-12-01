# Mail Template Subscriptions

Odoo-20-Modul zur zentralen Verwaltung von E-Mail-Abonnements am Benutzerprofil
(**Opt-out-Prinzip**). Administratoren markieren Mail-Templates als
„benutzer-abonnierbar“. Interne Benutzer können diese Templates danach
individuell abbestellen. Abgemeldete Benutzer werden beim Versand
herausgefiltert, auch wenn sie Follower oder explizite Empfänger sind.

## Installation

```bash
./odoo-bin -c odoo.conf -d <db> -i mail_template_subscription
```

Abhängigkeit: `mail`. Den Pfad zu diesem Repository in `addons_path` aufnehmen.

## Funktionen

| Bereich | Funktion |
|---|---|
| Template (Admin) | Toggle **Benutzer-Abonnement möglich** (`is_user_subscribable`) im Reiter *Optionen*, Listenspalte und Suchfilter |
| Template (Admin) | Smart-Button **Abgemeldet** → Liste der abgemeldeten Benutzer mit Bulk-Action *Abonnieren* |
| Benutzer | Reiter **Benachrichtigungen** im Benutzerformular und unter *Meine Einstellungen*, mit einem Toggle je Template (standardmäßig AN) |
| Benutzer | Smart-Button **Abgemeldet** → Liste der abgemeldeten Templates mit Bulk-Actions *Abonnieren* / *Abmelden* |
| Versand | Abgemeldete Benutzer erhalten weder E-Mail noch Posteingangs-Benachrichtigung |
| Audit | Jede Änderung wird im Chatter des Benutzers protokolliert (Autor, Zeitpunkt, Template) |
| Menü | *Einstellungen → Technisch → E-Mail → Vorlagen-Abonnements*: Gesamtübersicht |

## Architektur

```mermaid
erDiagram
    res_users ||--o{ optout_rel : "optout_template_ids"
    mail_template ||--o{ optout_rel : "optout_user_ids"
    optout_rel {
        int user_id
        int template_id
    }
    mail_template_subscription {
        bigint id "user_id * 1000000 + template_id"
        int user_id
        int template_id
        bool is_subscribed "NOT EXISTS opt-out"
    }
```

**Datenmodell**
- Die einzigen gespeicherten Daten sind die Opt-outs in der Pivot-Tabelle
  `mail_template_subscription_optout_rel`. Es gibt keine Vollredundanz.
- `res.users.optout_template_ids` und `mail.template.optout_user_ids` sind zwei
  Many2many-Felder auf **derselben** Relation. Dadurch sind beide Seiten automatisch synchron.
- `mail.template.subscription` ist ein SQL-View-Modell (`_auto = False`) mit den Zeilen
  *interne aktive Benutzer × abonnierbare aktive Templates*:
  - `is_subscribed` wird über `compute` gelesen, über `compute_sql` gesucht und
    gruppiert und über `inverse` geschrieben.
  - Das Schreiben legt eine Opt-out-Zeile an oder entfernt sie.
  - Neue Benutzer und neu freigegebene Templates sind dadurch sofort „abonniert“.
- Alle Änderungen laufen über `res.users._set_mail_template_subscription`. Die Methode
  schreibt nur echte Änderungen und protokolliert jede im Chatter.

**Versandlogik**

```mermaid
flowchart LR
    A[template.send_mail] --> R
    B[Composer mass_mail] --> R
    C[Composer comment / message_post_with_source] --> R
    R["mail.template._generate_template_recipients<br/>(filtert partner_ids, partner_cc_ids, email_to, email_cc)"]
    C -- "Context: mail_template_subscription_template_id" --> N
    N["mail.thread._notify_get_recipients<br/>(filtert Follower & Empfänger, inbox + email)"]
```

| Override | Datei | Warum |
|---|---|---|
| `mail.template._generate_template_recipients` | `models/mail_template.py` | Zentrale Stelle, an der alle Template-Versandwege Empfänger rendern |
| `mail.compose.message._action_send_mail_comment` | `wizard/mail_compose_message.py` | `mail.message` kennt sein Template nicht, deshalb wird die ID per Kontext weitergegeben |
| `mail.thread._notify_get_recipients` | `models/mail_thread.py` | Entfernt abgemeldete Benutzer aus Follower- und direkten Benachrichtigungen |

Gefiltert wird nach dem Partner des Benutzers **und** nach seiner normalisierten
E-Mail-Adresse. Das erfasst auch Adressen in `email_to` und Dubletten-Kontakte.
Wird das Flag am Template entfernt, bleiben die Opt-outs gespeichert, werden aber ignoriert.

**Sicherheit** (`security/ir.access.csv`, Odoo 20 `ir.access`)
- Interne Benutzer lesen und schreiben nur ihre eigenen Abonnement-Zeilen.
- Administratoren lesen und schreiben alle Zeilen.
- Das One2many am Benutzer ist `user_writeable`, damit es auch unter *Meine Einstellungen*
  bearbeitbar ist.

## Struktur

```
mail_template_subscription/
├── __manifest__.py
├── data/mail_template_data.xml               Demo-Template „Kontakt: Update-Benachrichtigung“
├── i18n/                                     de.po + .pot
├── models/
│   ├── mail_template.py                      Flag, Opt-out-M2M, Smart-Button, Empfängerfilter
│   ├── mail_template_subscription.py         SQL-View, Toggle, Bulk-Actions
│   ├── mail_thread.py                        Follower-/Benachrichtigungsfilter
│   └── res_users.py                          Opt-out-M2M, Reiter, Smart-Button, Chatter-Log
├── security/ir.access.csv
├── views/
│   ├── mail_template_views.xml
│   ├── mail_template_subscription_views.xml
│   └── res_users_views.xml
└── wizard/mail_compose_message.py            Template-ID per Kontext weitergeben
```