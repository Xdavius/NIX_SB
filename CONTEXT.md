# Protection de publish — 1 janvier 2027

Authentification gh rétablie par l’utilisateur. Le ruleset GitHub
`publish-integrity` (31033380) est actif pour refs/heads/publish seulement :
suppression et force-push interdits sans exception, même à la CI.

GitHub refuse l’application intégrée Actions comme acteur de contournement sur
ce dépôt personnel (422). Alternative préparée : statut obligatoire
`publish-index-verified` émis par l’application GitHub Actions (15368), sur le
SHA exact du nouveau commit d’index, avant d’avancer sa référence. Le job publish
reçoit statuses:write uniquement ; un échec d’attestation interdit l’avancement.

`publish-ci-validation` (31033428) est créé mais DÉSACTIVÉ jusqu’à la fusion de
la PR #26 intégrant cette émission de statut. Ne pas l’activer avec l’ancien
contrôleur. Les JSON de configuration cible sont dans .github/rulesets/.
L’activation reste une opération GitHub, distincte du versionnement des JSON.

Validation locale : ci/check.sh réussi, avec 125 tests Python, évaluations Nix,
actionlint/shellcheck et signature/archive/import avec clé jetable.
Test GitHub réel sur une branche/règle temporaire : commit sans statut refusé,
et faux statut de même nom émis par jeton utilisateur refusé. Test supprimé,
index publish inchangé. Les protections de main et des tags ne sont pas modifiées.
Cette politique impose une approbation par Actions, pas un seul workflow :
les personnes pouvant modifier les workflows restent dans la frontière de confiance.

# Ajout hid-t150 au catalogue — 1 janvier 2027

À la demande de l’utilisateur, l’ajout fait partie de la PR #26 existante.
Le catalogue compte neuf pilotes : `hid-t150` réutilise le paquet du même
`kernelPackages` pour les quatre profils/variantes. Aucun packaging local,
activation matérielle ou changement de GLF-OS dans cette passe.

Validation : test Python du catalogue réussi ; contrats Nix des quatre combinaisons
évalués sans compilation après actualisation du lock temporaire ignoré. Les pins
résolus donnent hid-t150 1.0, Linux 7.3.10 pour current/default, current/latest et
testing/default, et Linux 7.4 pour testing/latest. Les flags Kbuild reprennent
kmodigest et DEPMOD=true. Compilation, certificats produits et test sur volant
ne sont pas validés par cette évaluation ; aucune publication de production.

# Décision du 1 janvier 2027 : index de publication et consommateur GLF-OS

Cette décision remplace le suivi de GitHub Latest et la limite de sept releases.
Le consommateur cible est le dépôt local `glf-os`, pas un autre dépôt Nix.

- `main` déclenche la CI ; `publish` est une branche indépendante créée par la CI,
  avec seulement `index.json` et une flake générée. Aucun historique de main copié.
- Après intégration du main actuel (PR #23/#24), l’assemblage v3 et les tags
  fondés sur les identités des archives sont conservés, avec `publication.json`.
  L’annonce exige les quatre parcours réussis : une variante retenue après échec
  ne peut pas faire avancer l’index, conformément à la demande. Les formats v2
  historiques restent vérifiés. La détection réutilise un candidat indexé ou
  retrouve une release complète non indexée pour reprendre sans nouvel upload.
  Le nouveau résolveur ne dépend plus de GitHub Latest. L’étiquette est
  alignée après indexation sur la sélection effective pour la compatibilité des
  anciens glf-update ; un ancien pipeline ne peut pas la faire régresser.
- Publication puis téléchargement et validation des douze fichiers avant toute
  annonce. L’index associe SHA source complet, tag exact, date UTC, numéro du
  workflow et hashes SHA-256 des fichiers. Les snapshots sont immuables.
- Avancement Git sans force depuis le parent lu, sous verrou CI global partagé
  avec le nettoyage. Une ancienne exécution ne remplace pas une sélection plus
  récente ; un conflit interdit le nettoyage.
- Toutes les publications des 168 dernières heures restent indexées, même
  plusieurs par jour ou au même SHA source avec des channels différents. La
  dernière fonctionnelle reste conservée au-delà. Seules les releases expirées
  non référencées sont supprimées. Les générations locales ne sont pas touchées.
- Une release complète déjà publique peut réparer une indexation échouée sans
  nouvel upload. Le nettoyage est repris au passage suivant. Les brouillons
  incomplets restent protégés et nécessitent un examen, sans écrasement automatique.
- Le résolveur `glf-os/modules/glf-apps/glf-kernel-center/resolve.py` sélectionne
  un snapshot exact de publish, vérifie les hashes des métadonnées et aligne
  source, huit manifestes et channels dans son lock temporaire existant.
  Les anciens chemins d’inputs restent des alias follows non-flake pour la
  première mise à jour depuis un résolveur déjà installé. Leur éventuelle surcharge
  ne change pas la publication consommée. `glf-update` conserve son automatisation. L’overlay valide aussi l’appartenance
  à l’index et les hashes des fichiers, sans modifier l’API des paquets NIX_SB.

Validation locale : suite `ci/check.sh` réussie (123 tests Python, actionlint,
shellcheck, évaluations Nix, signatures et archive/import Nix avec clé jetable).
Un test Git/Nix natif vérifie main avancé sans publication, maintien du lock
précédent puis mise à jour cohérente via publish. Les 91 tests Secure Boot GLF-OS
passent, avec évaluations Nix sans réseau. Les scénarios d’expiration, de
publication incomplète/altérée, d’index indisponible et de conflit sont couverts.

Producteur préparé sur `feat/publication-index` pour une PR vers main ;
consommateur GLF-OS encore local. Aucune fusion, publication de production ou
suppression d’artefacts réels effectuée dans cette passe. Fusionner/publier NIX_SB avant de
déployer le consommateur GLF-OS. Les règles GitHub réservant publish à la CI restent
à configurer ; elles ne sont pas appliquées par les fichiers du dépôt.

# Décision du 31 décembre 2026 : migration Xbox

- xone 0.6.2 est empaqueté localement dans pkgs/drivers/xone avec tag et hash fixes.
- xonedo et xpad-noone sont retirés du catalogue, désormais composé de huit drivers.
- GLF-OS adapte son module hardware.xone : xpad natif conservé, priorité à
  xone_wired, mt76x2u bloqué et firmware Xbox conservé. Cette modification
  inter-dépôts est explicitement demandée et remplace les anciennes restrictions
  de périmètre ci-dessous.
- Publier le nouveau catalogue signé avant le déploiement du consommateur migré.
- Les sections suivantes sont historiques ; elles ne valident pas cette migration.

# Décision actuelle : centre noyau et drivers GLF

NIX_SB gère le choix du noyau depuis nixpkgs, les drivers GLF et la signature.
Ne modifier aucun code GLF-OS ni ancien dépôt de driver. Tests légers uniquement
pour cette passe : aucun build de noyau ni test VM.

## Architecture

- kernel.json sélectionne linuxPackages_6_18 ; flake.lock fixe nixpkgs et donc
  la version exacte (6.18.57 actuellement).
- default.nix reçoit pkgs et expose kernelPackages, kernel, drivers, modulesTree,
  certificates, boot-tools et rocky-shim. La flake exporte aussi legacyPackages.
- Le consommateur réutilise cet ensemble, sans choisir un autre noyau pour les drivers.
  callPackage doit recevoir le même nixpkgs que le dépôt pour la signature CI.
- Fanatec et new-lg4ff sont vos définitions, maintenues directement dans pkgs/drivers.
  Elles récupèrent leurs sources amont avec version/hash fixes. Aucun remplacement
  par les définitions nixpkgs. Provenance détaillée dans docs/drivers.md.
- Catalogue JSON : path local ou package de kernelPackages.
- Sous-flake, second lock, références input/git et synchronisation des anciens
  dépôts retirés. Les modifications de drivers se font ici, en revue.
- Noyau enrichi et certificats partagent l’arbre de modules approuvés. L’image
  enrichie ne sert pas à compiler les drivers, ce qui évite une boucle.
- L’UKI et l’initrd restent spécifiques à chaque poste.

## Signature

Paquet glf-secureboot, commandes glf-secureboot-install et glf-secureboot-sign.
Client et workflows GitHub dans NIX_SB : validation puis signature dans un job
protégé séparé, bootstrap manuel unique refusant d’écraser les secrets existants.
La clé privée reste hors dépôt/store/artefacts. Aucun secret créé ni workflow
distant déclenché. Configuration des protections décrite dans SIGNING-SERVICE.md.

## Conventions et validation

Documentation en français. Consigner les décisions et les résultats réels.
Les résultats de build/VM historiques ne valident pas la refonte actuelle.
La validation de compilation, de chargement des drivers et du parcours de
signature réel reste à réaliser séparément avant déploiement.

Résultats de la centralisation : nix flake check --no-build réussi (noyau
6.18.57 et ses deux drivers), test léger du catalogue réussi, shellcheck,
actionlint et git diff --check réussis. Aucun build ni test VM exécuté.

## Catalogue complet et version NVIDIA

Les sept drivers externes repérés dans GLF-OS/develop sont approuvés :
hid-fanatecff, new-lg4ff, xone, xpadneo, hid-tmff2, v4l2loopback et nvidia-open.
Les pilotes natifs restent couverts par le noyau ; xpad-noone est explicitement
désactivé. v4l2loopback réutilise nixpkgs avec DEPMOD=true pour l’agrégation.
NVIDIA 615.71.09 et ses hashes sont gérés ici dans pkgs/drivers/nvidia/version.json.
Le paquet complet sb.nvidia et les modules sb.drivers.nvidia-open partagent cette
même définition. L’activation reste côté poste, sans modification GLF-OS.
Validation du catalogue complet : évaluation Nix --no-build réussie pour les sept
modules et NVIDIA complet, assertions de cohérence noyau/NVIDIA réussies, test
Python catalogue et git diff --check réussis. Aucune compilation effectuée.

## Ajout xonedo

Huitième entrée : OpenGamingCollective/xonedo, commit
982cbcb019ae4d2bee5ae69385223409ee555c88. Définition locale, installation Kbuild
avec kmodigest, répertoire extra/xonedo pour distinguer les fichiers de xone.
Même noms de modules xone_* : le poste doit choisir l’une des variantes.
Aucun remplacement automatique de xone/xpadneo ni changement GLF-OS.
Validation xonedo : nix flake check --no-build et test léger du catalogue réussis,
git diff --check propre. Aucun build, chargement matériel ou test VM exécuté.

Suite légère complète relancée à la demande de l’utilisateur : ci/check.sh
réussi (code 0), évaluation Nix de toutes les sorties dont huit drivers, noyau
6.18.57 et NVIDIA 615.71.09, shellcheck/actionlint et 9 tests Python réussis.
Le refus « dépôt public » affiché est un test négatif attendu du client simulé.
Aucun appel GitHub réel, aucune clé créée, aucun build ni démarrage VM.

## Validation réelle autorisée et exécutée

L’utilisateur a demandé de passer aux vrais builds/tests. Résultats détaillés
et limites dans docs/VALIDATION.md : noyau et UKI construits, 29 certificats des
8 drivers présents, signatures PE réelles avec clé jetable, démarrages Secure Boot
réussis en VM pour xone puis xonedo, module altéré refusé. Les pilotes de volants,
xpadneo, v4l2loopback et modules Xbox testés se chargent. NVIDIA n’a pas été testé
sur GPU. Ni CI distante ni clé persistante ni installation sur l’hôte.
Correction du script d’export pour remplacer les anciens fichiers en lecture seule.

## Branches par version

À la demande de l’utilisateur, la refonte est publiée sur Rising, nom de la version
GLF-OS ciblée. Une branche par version : chaque push lance validation et build,
les PR gardent les contrôles légers. Les artefacts et release.json identifient
la branche et le commit. La signature exige --ref explicite et branche protégée,
avec la même clé persistante du dépôt. Aucune génération de clé par version.
La protection Rising et les autorisations d’environnement ne sont pas configurées
par les fichiers du dépôt ; elles restent des réglages GitHub.
Validation avant publication Rising : suite ci/check.sh réussie, export des images
avec release.json réussi ; le manifeste identifie Rising et la révision nixpkgs.

## Préparation production

L’utilisateur demande la création de la clé réelle et le parcours de récupération.
Inspection : glf-signing contient encore les deux secrets de test (empreinte du
certificat 50AF89E91B921AAC33E91A6CC48497658B5DC5E32ABB561AF7A15CF226DCC08C).
Créer une clé distincte dans glf-signing-production, jamais remplacer la clé test.
Environnements production et bootstrap préparés avec reviewer Xdavius et branche
Rising autorisée. Un jeton temporaire Environments:write doit être fourni dans
GLF_KEY_ADMIN_TOKEN ; ne pas réutiliser/transférer l’authentification locale.
Le workflow doit être sur la branche par défaut : choix demandé à l’utilisateur.
Aucune clé de production créée à ce stade. Récupération actuelle via client GitHub,
non adaptée à une flotte anonyme sans service intermédiaire ; voir documentation.

## Clé de production créée le 22 octobre 2026

Bootstrap 39764263507 approuvé par l’utilisateur et terminé avec succès.
Clé privée enregistrée dans glf-signing-production, jamais téléchargée.
Certificat public récupéré dans certificates/production, PEM/DER et empreinte
vérifiés : 633FDE4E911D1002BBD58B3945D02BC43F1B840E6F0D5C953B573E77A656BFBF.
Rising est maintenant la branche par défaut et reste protégée.
GLF_KEY_BOOTSTRAP_ENABLED remis à false ; secret temporaire GLF_KEY_ADMIN_TOKEN
retiré du bootstrap. Révoquer aussi le jeton personnel côté compte GitHub.
La signature de production reste désactivée jusqu’à sa validation dédiée ;
aucune signature de poste réel ni modification GLF-OS effectuée.

Test réel de signature autorisé avec publication des images fictives : run
39765656321 arrêté avant signature, release draft invisible au GITHUB_TOKEN
contents:read. Correctif : contents:write seulement sur le job de validation.
La signature a été redésactivée après le lancement du test. Aucune clé utilisée
par le run échoué. Demande conservée : glf-sign-fdb06e4dec284dada8c7187fa57a5ca9.

L’utilisateur a explicitement autorisé contents:write pour le seul job validate
et la suppression de l’approbation manuelle du job sign. Conserver la restriction
Rising, la protection de branche et la vérification des images. Le bootstrap
reste désactivé et sa revue manuelle distincte est conservée.

## Cible sans UKI — décision et première validation

L’utilisateur abandonne les UKI et les demandes de signature par poste :
NIX_SB doit publier noyau et chargeur signés une fois par version, accompagnés
du shim Rocky intact, de MokManager et du certificat public GLF. GLF-OS construit
son initrd localement, sans jeton de signature. Initrd et paramètres ne sont pas
authentifiés par cette chaîne. Aucun changement du dépôt GLF-OS autorisé.

La première étape est validée : tests/test_uefi.py, GLF_VM_BOOT_MODE=split,
GLF_VM_VARIANT=xonedo, démarre via shim Rocky et systemd-boot avec noyau signé
et initrd séparé. Secure Boot=1, lockdown integrity, pilotes chargés, module
altéré rejeté. GLF_VM_CORRUPT_KERNEL=1 confirme aussi le refus d’un noyau altéré
(Security Violation, aucun démarrage Linux). Clé jetable et firmware de VM
uniquement. Voir docs/VALIDATION.md.

La CI, les paquets de publication signés et l’installateur restent à migrer.
Le guide integration-glfos.md porte un avertissement : son ancien parcours
UKI ne doit plus être intégré. Systemd-boot peut être conservé pour la suite.

Pour mémoire, avant ce changement de cible, la signature automatique de production
avait réussi dans le run 39766464511, avec récupération et vérification des trois
images fictives. Ne pas confondre ce succès historique avec la future publication
sans UKI, qui n’est pas encore implémentée.


## Refonte centralisée autorisée et implémentée localement

Après refus de l’auto-review, l’utilisateur a explicitement confirmé le
remplacement complet du service par poste, suppressions incluses. Le workflow
sign-request et le client github_sign sont retirés. Le workflow uki.yml conserve
son chemin mais construit sans UKI, signe via glf-signing-production puis publie
une release par branche/commit (draft jusqu’à la fin des uploads, pas de clobber).
ci/package-release.sh produit l’archive et release.json (URL/hash Nix/commit/branche).

API : argument racine signedReleaseFile facultatif, sb.signed=null sans lui ;
sinon bundle/kernel/bootloader vérifiés dans pkgs/signed. Paquet public
secureboot-certificate ajouté. Outils version 0.3.0, installateur sans réseau,
métadonnées version 2 (signedBundle/kernel/initrd/kernelParams). Entrées type 1,
conservation des générations, signatures et correspondance du noyau vérifiées.
Guide integration-glfos.md réécrit et docs actives mises à jour.

Tests réels locaux avec clé jetable : installation/rollback, refus signature
altérée et mauvais noyau, contrôles paramètres, signature/archive, hash NAR,
import réel fetchzip et construction du bundle Nix. Le test Nix utilise une copie
isolée du paquet avec certificat jetable, jamais la clé/certificat de production.
Reste : publication réelle après commit/PR/fusion, intégration GLF-OS et matériel.
Aucune publication distante ni modification de GLF-OS pendant cette refonte.


## Contrat GLF-OS précisé par l’utilisateur

channels-glfos est l’autorité pour les pins nixpkgs et nixpkgs-unstable par version.
GLF-OS ne doit PAS consommer la flake NIX_SB. La sous-flake modules/glf-apps
référence ce dépôt comme source flake=false et fournit les paquets par callPackage
via son overlay. Les exemples du guide ont été corrigés ; API racine déjà compatible.
Lecture seule des copies locales GLF-CHANNELS et glf-os : structure confirmée,
URL Git réelle utilisée localement :
https://framagit.org/gaming-linux-fr/glf-os/channels-glfos/glf-os-channels.git
L’URL groupe fournie n’est pas accessible via web ; pas de vérification distante.
Aucun fichier GLF-OS/channels modifié. La flake interne NIX_SB conserve pour l’instant
son ancien nixpkgs unstable : alignement CI sur le socle channels encore à réaliser,
sans prétendre que les tests précédents démontrent sa compatibilité avec GLF-OS.


## Responsabilité des mises à jour GLF-OS

Correction explicite de l’utilisateur : glf-update est responsable des mises
à jour, pas glf-boot. Le guide raccorde donc glf-secureboot-install au parcours
de glf-update après construction de la génération cible. Aucun code GLF-OS modifié.
Précision explicite de l'utilisateur : glf-boot n'est pas un composant GLF-OS,
mais un alias destiné à disparaître. glf-update est le seul updater ; ne prévoir
aucune intégration dépendant de cet alias.


## Alignement CI demandé, réalisé avec blocage de compatibilité découvert

Le dépôt Git channels réel est accessible (l’URL groupe ne l’était pas).
main distant = dc9d3bd4bf372fa8b0894bd565013aa0225eced0, identique au lock GLF-OS.
La flake NIX_SB et son lock suivent désormais glf-channels/nixpkgs et unstable.
Socle nixpkgs choisi conformément au module boot.nix GLF-OS (lecture seule).
ci/channels.py vérifie follows/pins et permet la comparaison avec un lock GLF-OS.
ci/build.sh trace channels et les deux pins dans le manifeste de publication.

ATTENTION : nix flake check échoue désormais sur rebuildImage absent.
Les deux pins channels (nixpkgs 26f4107e47e3ad0ffd0db220469ba83b6f6d96e8,
unstable 55bfb4d7437bd4e09ab7cba58a43bd68eb310044) fournissent 6.18.56,
aggregateModules présent mais rebuildImage absent. Ancien pin 02c087f fourni
6.18.57 et rebuildImage. Aucun changement channels ni GLF-OS effectué.
Choix nécessaire : mise à jour channels vers un pin compatible ou rétroportage
réel du mécanisme (pas simple alias). Ne pas prétendre les tests antérieurs
valident les pins alignés. Alignement lock vérifié, évaluation globale bloquée.


## Deux canaux exigés : current et testing

Correction utilisateur : glf-os-channels pour la version actuelle, testing-channels
pour testing. Noms/URLs vérifiés via code GLF-OS en lecture seule et git ls-remote.
La flake verrouille les deux dépôts ; testing-channels main = dbb24ffcb03dfd95d9474d76c953da0f0ec729e4.
Son nixpkgs résout vers 02c087f (rebuildImage présent), unstable vers 9fbb54b.
Les inputs testing peuvent suivre une branche : le lock fixe les commits résolus.
Ne pas exiger que original.rev existe, ni confondre testing avec unstable current.

Sorties internes préfixées testing- (packages/checks/devShells) en plus de current.
CI uki.yml orchestre matrice current/testing fail-fast=false via channel.yml,
chaînes indépendantes et statut global validate exigeant les deux réussites.
Artefacts, tags et descripteurs incluent le profil. GLF_CHANNEL choisit les sorties
pour ci/build.sh et ci/check.sh. Le paquet signé vérifie aussi le profil du manifeste.
Current reste bloqué par rebuildImage absent ; testing s’évalue correctement.
Aucun GLF-OS ni channel modifié, aucune publication distante lancée.


## Exception temporaire current explicitement autorisée

L’utilisateur autorise la fusion et la publication testing uniquement, current
explicitement indisponible et non bloquant. uki.yml appelle seulement testing ;
current-unavailable affiche un avertissement sans construire ni signer. Le statut
validate exige le succès de testing : aucun échec testing n’est ignoré. Aucune
protection de branche ou restriction de secrets n’est supprimée.


## Première publication et correction de consommation

PR5 fusionnée (9539547) ; run 39820736098 : build/sign/publish testing réussis.
Current explicitement indisponible. Import réel a révélé que fetchzip décompressé
est refusé par Nix (fixed-output derivations must not reference store paths).
Correction : descripteur v2 avec archiveHash, fetchurl de l’archive compressée,
extraction et vérifications dans une dérivation normale. Le test embarque
maintenant une référence réelle au store pour couvrir ce cas.

## Channels mouvants — correction explicite de l'utilisateur

L'utilisateur refuse un second lock versionne dans NIX_SB et les PR automatiques.
flake.lock est supprime du depot et ignore. Les channels GLF main sont l'autorite.
secureboot-release.yml recoit le cron quotidien 05:23 UTC ; resolution unique par parcours,
lock temporaire transmis aux jobs et inclus dans l'archive de release.
Les commandes Nix utilisent path:$PWD pour inclure le lock ignore.
Le tag inclut les revisions du channel pour publier sans nouveau commit NIX_SB.
La presence de cette release publique evite de reconstruire/signer/publier.
Aucune PR ni commit automatique. Current reste explicitement indisponible.
L'ancienne proposition watch-channels.yml/update-channels.sh est retiree.
Changements locaux seulement : activation apres fusion sur la branche par defaut.
Validation : resolution reelle des deux channels depuis un checkout sans lock,
puis ci/check.sh complet reussi (evaluation testing, shellcheck, actionlint,
16 tests unitaires, 4 tests d'installation, signature/archive/import Nix avec
cle jetable). Tests de detection : absent, existant, draft, autre tag, erreur API.
Aucun build noyau, workflow distant, secret de production ou publication.

## Nom du workflow de publication

Le chemin historique .github/workflows/uki.yml est remplace par
.github/workflows/secureboot-release.yml. Les references precedentes a uki.yml
dans cet historique designent cet ancien nom. La documentation active utilise
le nouveau chemin ; le nom affiche et les identifiants de jobs sont conserves.
Validation : actionlint et git diff --check reussis.

## Retention automatique des releases

Demande utilisateur : conserver 7 releases maximum. Nettoyage apres publication
reussie via ci/prune_releases.py : 7 releases Secure Boot publiques au total,
tous profils/branches confondus, triees par published_at/id. La nouvelle release
est toujours preservee ; suppression des anciennes releases, assets et tags.
Brouillons et autres formats de tags exclus. Job publish serialise globalement.
Les anciens descripteurs peuvent perdre leur source de telechargement.
Validation : 8 tests avec API simulee, shellcheck, actionlint et diff --check
reussis. Aucun nettoyage distant execute ; activation apres fusion.

## Essai rEFInd avec sous-menu sur validation

Les changements CI precedents sont dans le commit 1c7a541 et la PR GitHub #9.
Branche d'essai actuelle : experiment/refind-generation-submenu.
L'utilisateur demande de reutiliser son multiboot/assets depuis
/etc/nixos/customConfig/secureboot-multiboot et d'ouvrir les generations avec
Entree sur l'icone GLF. Lecture seule du dossier fourni, copie des deux assets
dans experiments/refind/assets ; aucune modification du systeme hote.

Prototype pkgs/refind-experiment : rEFInd 0.14.2 amont avec option locale
submenu_on_select true, sources/hash fixes. Compilation TianoCore EDK2,
SDK historique 201903 (interfaces IntelFramework) et BaseTools du channel.
Compatibilite GCC/GCC5, stack protector desactive faute de runtime historique,
sections PE/SBAT alignees a 4096 pour les protections memoire de shim.
Sortie testing-refind-experiment uniquement experimentale, non branchee sur
la publication ou l'installateur de production. Voir experiments/refind/README.md.

Validation reelle : build via la flake testing reussi ; deux parcours VM avec
cle MOK jetable et shim Rocky reussis sur le binaire final (BaseTools 202608).
Entree ouvre le sous-menu, Echap revient, l'entree fictive generation 41 demarre ;
une autre entree sans option conserve le demarrage direct. Secure Boot=1,
lockdown integrity, pilotes xonedo charges, module altere rejete. Deux entrees
de test avec le meme noyau/initrd et des parametres distincts : pas encore un
rollback entre deux systemes GLF-OS complets. Captures dist/refind-preview et
journaux dist/uefi-xonedo-refind[-other]-serial.log. Aucun secret de production.
Integration des vraies generations, installation, publication signee de rEFInd
et validation materielle restent a faire ; modifications non committées.

## 2026-10-24 — intégration du module multiboot existant

Sur `experiment/refind-generation-submenu`, le prototype devient `pkgs/refind`
et est intégré à la construction/signature de release (troisième image signée).
`modules/multiboot.nix` expose glf.secureboot et glf.multiboot, utilise le packageSet
de glf-apps et le hook NixOS par génération. `glf-update` reste le seul updater.
Assets d’origine copiés dans pkgs/multiboot-assets ; module /etc/nixos inchangé.
Le nouvel outil glf-multiboot conserve installation/retrait, découverte firmware,
identités OS, respect canTouchEfiVariables, makeDefault et nettoyages ciblés.
Les installations non marquées sont protégées. Les générations sont sélectionnées
sur leurs fichiers installés et closures disponibles ; limite d’affichage sans
suppression. Retour vers systemd-boot en désactivant seulement glf.multiboot.

Validation : contrôles testing-ci, signatures/import archive et module NixOS
passent. VM avec le véritable installateur : deux fixtures 41/42, menu graphique,
Entrée/Échap/sélection de 41, Secure Boot et lockdown actifs, module altéré refusé.
Correction importante : chemins EFI avec antislash dans les sous-menus rEFInd,
assets absolus depuis EFI/BOOT. Guide et migration : docs/MULTIBOOT.md.
Pas de test matériel ni rollback entre deux systèmes GLF complets ; SDK EDK2
historique à réévaluer avant déploiement. Aucun commit/push de cette intégration
ni installation sur l’hôte à ce stade.

Fond multiboot : source SVG vectorisée à partir du PNG fourni, fond #2f302f
et texte/logo conservés sous forme de contours (reconstruction approximative).
Le paquet multiboot-assets génère au build un PNG 1920x1080 RGB8 opaque,
non entrelacé, compression sans perte et sans métadonnées (~28 ko).
Le PNG original reste une référence et l’icône du menu est inchangée.
Validation VMware encore nécessaire ; la compression ne réduit pas le tampon
image décodé. Secure Boot est maintenant activé par défaut dans le module,
multiboot reste false ; évaluation Nix des défauts et opt-out réussie.

## 2026-10-26 — ajout xpad-noone et openrazer au catalogue

À la demande de l’utilisateur, le catalogue passe à dix entrées : xpad-noone
et openrazer réutilisent les paquets du même kernelPackages que les autres
drivers. L’ancienne exclusion de xpad-noone du catalogue est levée ; aucune
activation ni modification GLF-OS. Documentation et contrat Nix mis à jour.

Validation : test Python du catalogue et git diff --check réussis ; évaluation
de checks.x86_64-linux.testing-packages.drvPath réussie sans build après
résolution des channels dans le lock temporaire ignoré. Le pin nixpkgs testing
résolu est 3ec636362e1816bc2f0888fa0fa2c69f1bc9e504 (noyau 6.18.58).
Aucune compilation, validation matérielle, signature ou publication effectuée.


## 2026-11-05 — deuxième variante noyau latest

Demande utilisateur : ajouter un build linuxPackages_latest à côté du noyau
actuel et permettre un futur choix dans GLF-OS. Argument racine kernelVariant
("default" par défaut, ou "latest"), appliqué au packageSet complet, drivers,
modulesTree et image enrichie. kernel.json reste linuxPackages_6_18.
La CI testing utilise une matrice default/latest, artefacts et tags distincts ;
les deux variantes sont obligatoires. Current reste indisponible.
Les descripteurs/manifeste portent kernelVariant ; consommation signée refusée
si la variante ne correspond pas. Compatibilité des anciens descripteurs
associés à default conservée. Rétention inchangée : sept releases au total.
Guide integration-glfos.md complété pour le futur sélecteur ; aucun GLF-OS modifié.

Validation locale : évaluation testing-latest-packages réussie sans build,
versions du lock temporaire local : default 6.18.58, latest 7.3. Tests du sélecteur,
des tags, détection des releases, rétention, catalogue et consommateur signé
réussis. Syntaxe bash et diff --check vérifiés.
La préparation du shell testing-latest-ci échoue sur une dépendance amont
config.guess (HTTP 404) : suite ci/check.sh complète non exécutée, compilation
des noyaux/drivers et tests matériels non validés. Aucune signature ni publication.


## 2026-11-05 — configuration noyau déplacée

À la demande de l’utilisateur, kernel.json est déplacé dans pkgs/kernel/kernel.json.
Il définit les deux variantes : default = linuxPackages_6_18, latest = linuxPackages_latest.
select.nix et les métadonnées de ci/build.sh lisent cette même configuration ;
aucun nom de famille noyau n’est codé en dur dans ces consommateurs.
Les références antérieures au fichier racine dans cet historique sont obsolètes.


## 2026-11-05 — branche par défaut main

À la demande de l’utilisateur, Rising est renommée main et main devient la
branche par défaut GitHub. L’ancienne main est conservée sous
main-archive-2026-11-05. La protection validate obligatoire, enforce_admins
et le refus des force-push sont conservés. Les restrictions de branche des
environnements glf-signing-production et glf-key-bootstrap ciblent main.
Les conditions de signature/publication et la documentation suivent main ;
Rising reste le nom de la version GLF-OS. Les références historiques à la
branche Rising sont donc obsolètes. Aucun secret ni workflow de signature déclenché.


## 2026-11-05 — correction du test de détection des releases latest

La CI de la PR #15 passe sur default, mais échoue sur latest dans
test_release_needed : héritage de GLF_KERNEL_VARIANT=latest avec une fixture
de tag default. Le test fixe explicitement sa variante et couvre les deux,
y compris le refus de réutiliser une release de l’autre variante.

## 2026-11-05 — latest publié en 7.2, suivi séparé du vrai latest

À la demande de l’utilisateur après l’échec NVIDIA 615.71.09 sur 7.3,
la variante publiée latest est figée sur la famille linuxPackages_7_2.
Les versions correctives continuent de suivre le nixpkgs du channel GLF.
Le fichier pkgs/kernel/kernel.json déclare aussi upstream-latest, qui suit
linuxPackages_latest ; default reste linuxPackages_6_18.

Le workflow indépendant kernel-regressions.yml construit le vrai latest et
le catalogue complet via testing-upstream-latest-kernel/certificates, avec
--keep-going et les logs de build. Exécution quotidienne, manuelle ou sur
changement des définitions noyau/drivers. Lock et diagnostics conservés sept
jours. Un échec est visible mais ne bloque pas validate ni les releases.
Aucun accès aux secrets, aucune signature/publication pour upstream-latest.
Les tags de release continuent de refuser cette variante de test.

Validation : suite ci/check.sh complète réussie sur le lock local précédent,
actionlint/shellcheck, contrôles Nix et tests de signature avec clé jetable inclus.
Compilation réelle NVIDIA 615.71.09 réussie sur 7.2.12. Après actualisation du
lock temporaire, testing 31ecbaca résout latest vers 7.2.13 et upstream-latest
vers 7.3 ; contrat Nix testing-latest-packages évalué avec succès.
Aucune signature de production ni publication effectuée pendant cette correction.

## 2026-11-05 — une release commune avec deux archives

Correction explicite de l’utilisateur : les deux noyaux doivent être dans la
même release GitHub marquée Latest. La CI résout maintenant un lock commun en
amont de la matrice default/latest. Les deux parcours ne font que valider,
construire, signer et préparer leurs artefacts. Un seul job publish attend leur
réussite et publie glf-secureboot-default.tar.gz et glf-secureboot-latest.tar.gz,
avec release-default.json/release-latest.json et build-default.json/build-latest.json.

Tag commun secureboot-testing-bundle-... ; commit, branche, profil et pins doivent
être identiques. Le hash de chaque archive et son URL sont vérifiés avant toute
création de release. Publication draft puis promotion publique/Latest après les
six uploads ; aucune publication partielle si un noyau manque ou échoue.
Détection d’une release existante seulement si les six fichiers sont présents,
erreur explicite en cas de release publique incomplète. Aucun remplacement des
anciennes releases. La rétention reconnaît les anciens et nouveaux tags et
conserve sept releases au total. Le consommateur épingle le descripteur de sa
variante ; son API et les anciens descripteurs restent compatibles.
Le workflow de régression upstream reste indépendant et sans publication.

Contrôles ciblés : 24 tests de tags, détection, bundle/publication simulée et
rétention réussis ; actionlint, shellcheck et git diff --check réussis.
La publication simulée vérifie l’upload des deux variantes avant promotion et
l’absence d’appel API si une archive manque. Aucun appel de publication réel
ni usage d’une clé de production pendant cette refonte.

## 2026-12-02 — NVIDIA 620 pour les deux variantes publiées

Les entrées `default` et `latest` de `pkgs/drivers/nvidia/version.json` sont
alignées sur NVIDIA 620.85.02, avec les mêmes cinq hashes : x86_64, aarch64,
modules open, settings et persistenced. `upstream-latest` suit le channel.
Le README et les guides pilotes, usage, CI et intégration reflètent ces pins ;
le guide d’intégration référence Linux 7.3 pour `latest`, conformément au JSON.
Les mentions de NVIDIA 615 dans les comptes rendus précédents décrivent
les validations historiques, pas les pins actuels.

Validation de cette mise à jour : les cinq tests de `test_kernel_variant.py`
passent et `git diff --check` réussit. Aucune compilation complète ni validation
sur GPU de NVIDIA 620.85.02 effectuée pendant cette mise à jour.

## 2026-12-02 — restauration des sources Rocky shim dans la MR NVIDIA

La correction shim du commit `38268a1`, présente sur la branche
`fix/nvidia-default-615-shim-source`, était absente de la branche NVIDIA 620.
Sa partie shim est reprise : archive officielle Rocky 10.2 en priorité et dépôt
Rocky 10 en secours, avec le même RPM 16.1-2.el10 et la même empreinte SHA-256.
Le téléchargement de l’archive a confirmé cette empreinte ; le lien source
et le comportement de secours sont documentés dans `docs/ENROLLMENT.md`.
La commande `nix build` du paquet corrigé réussit avec le nixpkgs local ;
les sorties présentes dans le store peuvent être réutilisées. Les rapports
de signatures PE de shim et MokManager sont présents. `git diff --check` réussit.

## 2026-12-08 — réactivation du channel stable et publication commune

Le channel GLF stable suit `main` de `glf-os-channels`. Le commit résolu
`92ed282` et le channel testing `9fa1929` fournissent tous deux nixpkgs
`ddb397f` et nixpkgs-unstable `c555305`. La CI valide les deux profils et
leurs variantes default (6.18) et latest (7.3) avec un lock partagé.
La signature conserve l'environnement de production et la branche main protégée.

Une release GitHub Latest attend les quatre archives et leurs huit métadonnées.
Les noms stables sont conservés pour glf-update. Les fichiers testing utilisent
les suffixes testing-default et testing-latest. Le tag secureboot-bundle
identifie le commit NIX_SB et les pins des deux channels. La rétention reste
limitée à sept releases et reconnaît les anciens tags.

Les tests ciblés de publication et rétention passent. Le parcours local de
signature avec clé jetable, empaquetage des quatre variantes et import Nix passe.

Les pins sont maintenant séparés par profil dans kernel.json et version.json.
Le stable conserve Linux 6.18/7.3 et NVIDIA 620.85.02. Testing/default reçoit
ses propres entrées fixes (Linux 6.18 et NVIDIA 620.85.02). Testing/latest
reprend l'ancien upstream-latest pour le noyau et NVIDIA du channel. Le lock
local résout testing/latest vers Linux 7.3.7 et NVIDIA 620.73.04. L'évaluation
des quatre combinaisons et du contrat de paquets a réussi.

Les variantes default de main (current) et testing passent à Linux 7.3.
Current/latest reste sur la même famille et testing/latest suit toujours
linuxPackages_latest. Les pins NVIDIA sont inchangés.

## 2026-12-09 — rEFInd découplé du consommateur sans multiboot

Le bundle signé comparait le rEFInd publié au binaire local, ce qui imposait
sa compilation avec EDK2 même sans multiboot. Cette comparaison rejoint
`signed.verifiedBuild` ; les contrôles de hash, certificat et signature du
bundle restent actifs côté consommateur. La CI vérifie déjà que la signature
ne modifie pas le contenu PE des trois images.

`boot-tools` n’embarque plus les assets multiboot par défaut. La variante
`boot-tools-multiboot` les fournit ; le module NixOS la sélectionne uniquement
avec `glf.multiboot.enable = true`. Les commandes de retrait et de nettoyage
restent disponibles sans assets. La reproduction du test VM utilise désormais
la variante complète. Aucun changement de GLF-OS ni déploiement sur l’hôte.

Validation : 36 tests Python ciblés réussis (consommateur signé, multiboot,
configuration installateur, menus, migration du démarrage et variantes noyau).
Le test consommateur vérifie les dépendances Nix et le refus d’un rEFInd
différent pendant l’audit. Évaluation de `checks.x86_64-linux.multiboot-module`
réussie avec le lock local, sans build, avec assertions sur les dépendances
des installateurs activé/désactivé. `git diff --check` propre. Aucun build
de noyau, test VM, signature de production ou publication effectué.

## 2026-12-09 — compilation des quatre variantes sur les PR

Contrôle des runs GitHub : le stable était déjà réactivé. Le run main
48143465438 a validé, construit et signé les quatre combinaisons current/testing
et default/latest, puis publié la release. Sur la PR #22 (48268413007), les
quatre validations réussissaient mais les builds étaient explicitement ignorés
sur pull_request ; signatures et publication étaient également ignorées.

À la demande de l’utilisateur, les builds deviennent obligatoires sur les PR,
pour les deux profils et leurs deux variantes. Hors PR, la détection d’une
release existante conserve son rôle. Signature et publication restent limitées
à main protégée avec signature activée. Documentation CI mise à jour.

Validation locale : actionlint 1.7.7 réussi (analyse shellcheck désactivée,
aucun script shell modifié), test release-needed réussi et diff --check propre.
Le shell Nix de lint nécessitait de reconstruire de nombreuses dépendances :
sa préparation a été arrêtée et le binaire actionlint officiel utilisé dans
/tmp après vérification de son checksum. Les compilations des noyaux restent
à confirmer dans la nouvelle exécution CI.

## 2026-12-09 — retour aux contrôles légers sur PR

Après clarification avec l’utilisateur, les quatre builds complets sur PR sont
retirés : ils faisaient doublon avec les builds déjà lancés au push de branche.
Les quatre validations current/testing × default/latest restent actives sur PR.
La condition de build initiale est restaurée ; signature et publication restent
réservées à main protégée. Cette décision remplace celle de la section précédente.
Validation : actionlint 1.7.7 (sans shellcheck) et git diff --check réussis.
