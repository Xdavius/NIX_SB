# CI et index de publication GLF-OS

`main` porte le développement de Rising. La CI traite deux profils :

| Profil | Dépôt channels | Sorties internes NIX_SB |
| --- | --- | --- |
| `current` | `glf-os-channels` | `kernel`, `ci`, `checks.…packages` |
| `testing` | `testing-channels` | `testing-kernel`, `testing-ci`, `checks.…testing-packages` |

Chaque dépôt channels fournit son propre couple `nixpkgs` / `nixpkgs-unstable`.
Le socle noyau est le `nixpkgs` du profil. **Testing n’est pas l’entrée unstable
du canal current.** Les deux sources et leurs pins sont enregistrés séparément
dans un `flake.lock` temporaire ; aucun rafraîchissement implicite n’a lieu pendant un build.

Le workflow `secureboot-release.yml` exécute les deux profils via `channel.yml`.
Chaque profil vérifie et construit les variantes `default` et `latest`.
Le statut obligatoire `validate` exige la réussite des deux profils.
Le job `publish` dépend de `validate` : il ne démarre qu’après sa réussite.
Sur une PR, les quatre combinaisons profil/variante passent les contrôles légers,
sans compilation du noyau. Les builds complets sont exécutés au push sur `main` si une nouvelle release
est nécessaire. Les commits sur `publish` ne déclenchent pas ce workflow. La signature et la publication
restent désactivées sur les PR.

La signature exige une branche protégée autorisée dans l’environnement
`glf-signing-production` et `GLF_SIGNING_ENABLED=true`. Cette restriction vaut
pour les deux profils. Le job de publication a contents:write sans clé privée.
Le shim Rocky est conservé intact ; noyau, systemd-boot et rEFInd sont signés GLF.

Le tag `secureboot-bundle-HASH_BRANCHE-COMMIT-HASH_ARCHIVES` identifie une release
commune aux deux profils au format `bundleVersion = 3`. L’empreinte couvre les
commits, channels et hashes des quatre archives, comme l’assemblage existant.
Les publications historiques au format v2 restent reconnues. Chaque descripteur indique son profil, sa variante, son
URL et ses hashes. Son manifeste indique le dépôt channels et les pins résolus.
La release devient publique après l’upload complet des quatre archives et
de leurs métadonnées. L’index est l’autorité de résolution ; l’étiquette GitHub
Latest reste un alias de compatibilité pour les anciens postes. Les descripteurs stables conservent leurs noms pour
`glf-update`. Les fichiers testing utilisent le suffixe `testing-default` ou
`testing-latest`.
Les artefacts Actions expirent après sept jours.

## Index sur la branche publish

`publish` est une branche indépendante, créée automatiquement par la CI lors de
la première publication réussie. Son premier commit n’a aucun parent ; elle ne
copie ni le code ni l’historique de `main`. Elle contient seulement :

- `index.json` : version 1, sélection `latest` et liste `publications` ;
- `flake.nix` : interface générée, avec la source et les huit métadonnées de
  la publication sélectionnée, toutes à des références exactes.

Chaque entrée porte le SHA source complet (`commit`), le tag unique (`tag`), la
date UTC GitHub (`publishedAt`), le numéro du workflow (`sequence`) et les SHA-256
des fichiers (`assets`) : douze fichiers de variantes et `publication.json` pour
le format v3. Les entrées enregistrent également les pins candidats (`channels`).
Le tag contient déjà le commit et les identités des
channels : plusieurs publications du même commit sont donc possibles.
`latest` est un pointeur **dans cet index**, jamais l’alias Latest de GitHub.

Le job `publish` suit ce parcours :

1. Vérifier les quatre archives locales et leurs identités communes.
2. Assembler les quatre variantes au format v3, créer une release en brouillon,
   uploader les fichiers de variantes et `publication.json` puis la rendre publique.
3. Télécharger tous les fichiers distants et revérifier les archives, les
   hashes, les URLs, les profils, les variantes et le candidat `publication.json`.
4. Lire l’index à un SHA précis de `publish`, ajouter l’entrée et appliquer la rétention.
5. Créer un commit enfant de ce SHA, lui associer le statut CI
   `publish-index-verified`, puis avancer la référence sans force-push.
6. Vérifier la visibilité de l’index, aligner l’étiquette GitHub Latest sur sa
   sélection puis nettoyer les releases expirées non référencées.

Une erreur avant l’étape 5 laisse l’index inchangé. Un conflit de référence est
refusé et interdit le nettoyage. Une erreur de nettoyage conserve l’index déjà
publié et se reprend lors du prochain passage. Une release publique complète
existante est revérifiée sans nouvel upload : cela permet de reprendre après
un échec d’indexation. Une release existante n’est jamais écrasée ; un brouillon
incomplet doit être examiné avant de relancer sa création.

Les mutations de release, d’index et le nettoyage partagent le verrou CI global
`secureboot-publication`, sans annulation du job actif. L’ordre d’exécution des
jobs ne détermine pas la sélection : le numéro du workflow empêche une ancienne
exécution ou sa relance de remplacer une annonce plus récente. Les mises à jour
Git refusent également un index concurrent ; sa référence est revérifiée avant
chaque suppression. Toutes les écritures sur `publish` doivent passer par ce job. L’étiquette
GitHub Latest est toujours alignée sur la sélection de l’index, même lorsqu’un
ancien pipeline termine après un plus récent. Si cet alignement échoue, l’index
vérifié reste disponible pour les nouveaux postes et le nettoyage est différé.

## Rétention glissante de 168 heures

L’index garde **toutes** les publications dont `publishedAt` appartient aux
168 dernières heures, y compris plusieurs publications le même jour. Il garde
aussi la dernière publication fonctionnelle, même plus ancienne. Une relance ne
change jamais la date de publication d’une release existante.

Le nettoyage supprime uniquement une release Secure Boot publique expirée et
absente de l’index courant, avec ses fichiers et son tag. Il vérifie d’abord que
les releases référencées existent. Les brouillons et les autres produits restent
intacts. Les anciennes releases au format historique sont soumises à la même
fenêtre temporelle, sans limite fixe de nombre. Un échec API interdit la suppression.
La rétention est appliquée à chaque passage réussi, y compris sans nouveau build.

La fenêtre concerne seulement les téléchargements distants. Les générations
NixOS et leurs dépendances conservées localement restent disponibles jusqu’à leur
collecte habituelle. Aucun mécanisme supplémentaire de rollback n’est ajouté.
Les artefacts temporaires Actions conservent leur expiration propre de sept jours.

## Mise en service

Fusionner d’abord NIX_SB et laisser une publication réussie créer `publish`.
Déployer ensuite le consommateur GLF-OS utilisant cet index. Il conserve les
anciens chemins d’inputs en `follows` pour que le résolveur déjà installé puisse
faire la première mise à jour. Ces alias n’altèrent ni les sources ni les artefacts
réellement sélectionnés depuis publish. Leurs anciens manifestes peuvent seulement
identifier le profil stable/testing pendant cette première transition ; le noyau
et ses pilotes utilisent toujours le nixpkgs de leur publication vérifiée. La branche ne doit
pas être précréée avec le contenu de `main`. Ses règles GitHub doivent permettre
les écritures du job CI et réserver les modifications à ce circuit, sans
force-push ni suppression de branche. Les règles de dépôt restent un réglage
GitHub ; ce changement de code ne les applique pas à distance.

## Protection de publish

Deux rulesets, sans exception de contournement, ciblent seulement
`refs/heads/publish`. Leurs définitions sont dans `.github/rulesets/` :

- `publish-integrity` interdit la suppression et les force-push, y compris à la CI.
- `publish-ci-validation` exige le statut `publish-index-verified`, avec GitHub
  Actions comme fournisseur imposé (application 15368). Un succès de même nom
  émis par un jeton utilisateur ne satisfait pas cette règle.

Le statut est associé au SHA exact du nouveau commit d’index, après vérification
des artefacts publiés et avant modification de la référence. Seul le job
`publish` dispose de `statuses: write`, en plus de `contents: write`. Une erreur
de création du statut empêche l’avancement de publish et le nettoyage.

Les rulesets sont des réglages GitHub : versionner leurs JSON ne les active pas.
Fusionner d’abord le workflow et le contrôleur émettant ce statut, puis activer
`publish-ci-validation`. L’activer avec l’ancien contrôleur bloquerait les
publications. Le ruleset d’intégrité peut être activé indépendamment.

Cette politique accepte uniquement des commits approuvés par la CI ; elle ne
restreint pas un seul workflow parmi tous les workflows GitHub Actions du dépôt.
Les droits de modification des workflows et la protection de main restent donc
la frontière de confiance. Elle évite une exception globale pour Actions, que
GitHub refuse comme acteur de contournement sur ce dépôt personnel.

## Channels mouvants, sans lock versionne

Le workflow `secureboot-release.yml` tourne chaque jour a **05:23 UTC** (06:23 en hiver,
07:23 en ete a Paris), sur push, sur PR et sur lancement manuel. Le cron devient
actif apres fusion sur la branche par defaut ; GitHub peut retarder son execution.

NIX_SB ne versionne plus `flake.lock`. Les branches `main` des deux channels GLF
sont les autorites sur les versions. Le job `resolve` genere un lock temporaire,
verifie les liens `follows` et transmet exactement ce lock aux jobs de validation,
construction et signature. Les commandes utilisent `path:$PWD` afin que Nix
inclue ce fichier ignore par Git. Aucun rafraichissement entre ces etapes.

Le candidat CI comprend le commit NIX_SB et les pins des deux channels.
La détection consulte l’index, puis la release à son tag exact. Si le candidat est
déjà publié, les validations restent exécutées, mais le build et la signature
sont omis. Le job de publication revérifie les fichiers et reprend le nettoyage.
Pour reprendre un upload réussi suivi d’un échec d’indexation, la détection peut
retrouver le candidat dans les releases publiques à partir de `publication.json`,
sans utiliser l’alias GitHub Latest. Aucun artefact existant n’est écrasé.
Un changement du channel peut produire une nouvelle publication au même commit,
sans PR ni commit automatique de sources. Une erreur API reste bloquante.

Le lock utilise est conserve dans chaque archive signee ; les quatre manifestes `build-*.json` tracent les
revisions. Pour reproduire une release, utiliser son commit NIX_SB et extraire
son `flake.lock` a la racine avant d'executer les commandes avec `path:$PWD`.
GLF-OS doit utiliser les memes revisions de channels pour consommer cette release.
La surveillance ne modifie aucun fichier GLF-OS.

Pour resoudre les channels manuellement puis lancer les controles :

```sh
nix flake update --flake "path:$PWD" --refresh
python3 ci/channels.py --profile current
python3 ci/channels.py --profile testing
GLF_CHANNEL=testing nix develop "path:$PWD#testing-ci" --no-update-lock-file --command bash ci/check.sh
```

`--glfos-lock /chemin/flake.lock` permet de comparer les revisions resolues a
celles du checkout GLF-OS correspondant. Les commandes sans rafraichissement
reutilisent le lock local ignore ; relancer la commande update pour suivre les
nouveautes des channels.


## Suivi du vrai dernier noyau

`current/default` et `current/latest` utilisent la famille Linux 7.3.
`testing/default` utilise aussi Linux 7.3, tandis que `testing/latest` suit
`linuxPackages_latest`. Les quatre builds alimentent la release commune.

Le workflow de diagnostic `kernel-regressions.yml` construit aussi
`testing-latest-kernel` et `testing-latest-certificates`. Il conserve les
logs, les versions Linux et NVIDIA et le lock résolu. Il tourne chaque jour
à 05:53 UTC, sur demande et lors des changements concernés. Ce parcours de diagnostic est consacré à la compilation.

## Une release commune aux quatre archives

Le job `resolve` fournit le même lock aux quatre combinaisons. Chaque parcours
valide, construit, signe et prépare son archive. Le job `publish` utilise
`contents:write` et attend les quatre signatures. Il vérifie l'identité des builds,
les pins, les URLs et les hashes avant de créer le brouillon.

| Profil / noyau | Archive | Descripteur | Manifeste |
| --- | --- | --- | --- |
| Stable / default | `glf-secureboot-default.tar.gz` | `release-default.json` | `build-default.json` |
| Stable / latest | `glf-secureboot-latest.tar.gz` | `release-latest.json` | `build-latest.json` |
| Testing / default | `glf-secureboot-testing-default.tar.gz` | `release-testing-default.json` | `build-testing-default.json` |
| Testing / latest | `glf-secureboot-testing-latest.tar.gz` | `release-testing-latest.json` | `build-testing-latest.json` |

L’assemblage existant `ci/assemble_release.py`, les métadonnées par variante et
`publication.json` sont conservés. Une publication indexée exige désormais la
réussite des quatre parcours : contrairement à l’ancien fonctionnement partiel,
une variante retenue après échec n’est pas annoncée comme une nouvelle révision.
Le job de publication est ignoré si une construction ou signature échoue ; le
contrôleur vérifie aussi que les quatre variantes correspondent au candidat.
Cela applique la règle demandée : un échec ne change pas l’index.

La release devient publique après les douze fichiers de variantes et celui de
`publication.json`. La détection refuse une release publique incomplète. Les anciens formats de tags restent reconnus par
la rétention temporelle de 168 heures.

## Sélection NVIDIA par canal et variante

`current/default`, `current/latest` et `testing/default` épinglent NVIDIA
620.85.02. `testing/latest` suit `kernelPackages.nvidiaPackages.latest` du
nixpkgs testing. Les contrôles vérifient que `sb.nvidia.open` correspond aux
modules du catalogue approuvé. Le manifeste conserve la famille de noyau
sélectionnée et la version NVIDIA évaluée.
