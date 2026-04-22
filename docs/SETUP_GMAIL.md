# 📧 Configuration Gmail — App Password SMTP

## Pourquoi un "App Password" ?

Depuis 2022, Google bloque l'accès SMTP avec ton vrai mot de passe
si la vérification en 2 étapes est activée.

La solution : créer un **App Password** (mot de passe dédié à une app).
C'est un mot de passe de 16 caractères que tu utilises UNIQUEMENT
pour cette application.

**Ton vrai mot de passe Gmail n'est jamais exposé.**

## Étapes

### 1. Active la vérification en 2 étapes (si pas encore fait)

```
myaccount.google.com
→ Sécurité
→ Vérification en 2 étapes
→ Commencer
```

### 2. Crée un App Password

```
myaccount.google.com
→ Sécurité
→ Vérification en 2 étapes
→ Faire défiler jusqu'à "Mots de passe des applications"
→ Créer un mot de passe d'application
```

Configuration :
```
Nom         : mcp-agent (ou ce que tu veux)
→ Créer
```

Tu obtiens un mot de passe de 16 caractères :
```
xxxx xxxx xxxx xxxx
```

### 3. Mets-le dans `.env`

```
GMAIL_FROM=ton-adresse@gmail.com
GMAIL_TO=destinataire@email.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
```

**Note :** Tu peux garder les espaces dans le mot de passe,
Python les gère correctement.

## Détails techniques SMTP

```
Serveur SMTP : smtp.gmail.com
Port         : 465 (SMTP over SSL — chiffré dès le début)
Chiffrement  : SSL/TLS

Alternative  : Port 587 avec STARTTLS
  → Dans ce cas, utiliser smtplib.SMTP() au lieu de SMTP_SSL()
  → server.starttls() avant server.login()
```

## Test rapide en Python

```python
import smtplib
from email.mime.text import MIMEText

msg = MIMEText("Test de connexion SMTP")
msg["Subject"] = "Test MCP Agent"
msg["From"] = "toi@gmail.com"
msg["To"] = "toi@gmail.com"

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login("toi@gmail.com", "xxxx xxxx xxxx xxxx")
    server.sendmail("toi@gmail.com", "toi@gmail.com", msg.as_string())
    print("Email envoyé !")
```

## Erreurs communes

### "Username and Password not accepted"
→ Vérifie que tu utilises bien l'App Password et pas ton vrai mdp
→ Vérifie que la vérification en 2 étapes est bien activée

### "SMTPAuthenticationError"
→ Régénère un nouvel App Password
→ Vérifie que l'adresse GMAIL_FROM est bien celle du compte Google

### "Connection refused"
→ Vérifie que ton firewall n'bloque pas le port 465

## En production

Pour un projet professionnel, utilise plutôt :

```
SendGrid   → sendgrid.com  — 100 emails/jour gratuit
Resend     → resend.com    — 3000 emails/mois gratuit
Mailgun    → mailgun.com   — 100 emails/jour gratuit
```

Ces services ont une meilleure délivrabilité (moins de spam) et
des APIs modernes plus simples que SMTP.
