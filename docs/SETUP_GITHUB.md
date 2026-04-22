# 🐙 Configuration GitHub — Personal Access Token

## Étapes pour obtenir ton token

### 1. Va sur GitHub Settings

```
github.com → ton avatar (en haut à droite) → Settings
```

### 2. Developer Settings

```
Settings → Developer settings (tout en bas à gauche)
         → Personal access tokens
         → Tokens (classic)
         → Generate new token (classic)
```

### 3. Configuration du token

```
Note       : mcp-agent (ou ce que tu veux)
Expiration : 90 days (recommandé)

Permissions à cocher :
  ✅ repo (toute la case) → accès en lecture aux repos
     └── repo:status
     └── repo_deployment
     └── public_repo
     └── repo:invite
     └── security_events
```

### 4. Copie le token

```
ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Important :** Tu ne verras le token qu'une seule fois.
Copie-le immédiatement dans ton `.env` :

```
GITHUB_PERSONAL_ACCESS_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GITHUB_USERNAME=ton-username-github
```

## Trouver ton username GitHub

Ton username est dans l'URL de ton profil :
```
https://github.com/TON-USERNAME
```

## Test rapide

```bash
curl -H "Authorization: token ghp_xxxx" https://api.github.com/user
# Doit retourner ton profil JSON
```

## Permissions minimales

Pour ce projet, on a besoin uniquement de :
- Lister tes repositories
- Lire les commits

Pas besoin d'écriture — ton code est en read-only sur GitHub.
