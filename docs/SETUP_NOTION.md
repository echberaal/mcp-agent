# 📝 Configuration Notion — Intégration API

## Étapes pour obtenir ta clé Notion

### 1. Crée une intégration Notion

```
notion.so/my-integrations
→ New integration
```

Configuration :
```
Name        : mcp-agent (ou ce que tu veux)
Logo        : optionnel
Associated workspace : ton workspace
Type        : Internal
```

Permissions nécessaires :
```
Content Capabilities :
  ✅ Insert content
  ✅ Read content
  ✅ Update content

Comment Capabilities :
  (pas nécessaire)

User Capabilities :
  (pas nécessaire)
```

### 2. Copie la clé secrète

```
Internal Integration Secret :
  secret_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Mets-la dans `.env` :
```
NOTION_API_KEY=secret_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 3. Donne accès à ta page parent

C'est L'ÉTAPE LA PLUS OUBLIÉE et source d'erreur !

```
1. Ouvre la page Notion où tu veux créer les sous-pages
2. Clique sur "···" (trois points) en haut à droite
3. Clique sur "Connections"
4. Cherche "mcp-agent" (ton intégration)
5. Clique dessus pour l'ajouter
6. ✅ Ton intégration a maintenant accès à cette page
```

### 4. Trouve le NOTION_PARENT_PAGE_ID

Méthode 1 — Via l'URL du browser :
```
URL : https://www.notion.so/Mon-Titre-de-Page-abc123def456789012345678

L'ID = les 32 derniers caractères SANS les tirets
     = abc123def456789012345678

Format avec tirets (UUID) :
     = abc123de-f456-7890-1234-5678xxxxxxxx
```

Méthode 2 — Via l'API Notion :
```bash
curl -H "Authorization: Bearer secret_xxx" \
     -H "Notion-Version: 2022-06-28" \
     https://api.notion.com/v1/search \
     -d '{"query":"Ma Page"}'
```

Mets l'ID dans `.env` :
```
NOTION_PARENT_PAGE_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

## Test rapide

```bash
curl -H "Authorization: Bearer secret_xxx" \
     -H "Notion-Version: 2022-06-28" \
     https://api.notion.com/v1/users/me
# Doit retourner les infos de ton intégration
```

## Erreurs communes

### "Could not find page with ID..."
→ Tu as oublié de donner accès à la page (étape 3)

### "API token is invalid"
→ Vérifie que tu as bien copié secret_xxx et pas autre chose

### "Insufficient permissions"
→ Vérifie les permissions "Insert content" dans l'intégration
