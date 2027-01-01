# Protection de publish — 1 janvier 2027

- Suite `ci/check.sh` réussie : 125 tests Python, actionlint, shellcheck,
  évaluations Nix et signature/archive/import avec une clé jetable.
- Contrôleur : statut `publish-index-verified` associé au SHA exact de l’index
  avant avancement de la référence ; une erreur de statut interdit cet avancement.
- API GitHub réelle : `publish-integrity` actif (31033380), suppression et
  force-push interdits sans exception. L’index existant n’a pas été modifié.
- Test isolé avec une branche/règle temporaire : commit sans validation refusé ;
  succès portant le même nom, émis par un jeton utilisateur, également refusé.
  La branche et la règle de test ont été supprimées.
- La règle `publish-ci-validation` (31033428) est préparée mais désactivée.
  Son activation et la vérification d’une mise à jour par la vraie CI restent
  à effectuer après fusion de la PR #26. L’ancien contrôleur ne fournit pas
  ce statut ; activer la règle avant sa mise à jour bloquerait les publications.

# Catalogue hid-t150 — 1 janvier 2027

- Réutilisation de `kernelPackages.hid-t150` ; le catalogue passe à neuf pilotes.
- Test Python du catalogue et `git diff --check` réussis.
- Évaluation Nix des quatre contrats de paquets réussie avec les channels
  actualisés : hid-t150 1.0, Linux 7.3.10 pour les variantes fixes et Linux 7.4
  pour testing/latest. Les flags du noyau incluent kmodigest et DEPMOD=true.
- Aucun build, signature de production, chargement de module ou test matériel
  pendant cet ajout. L’activation du volant reste côté consommateur.

# Index de publication — 1 janvier 2027

- Suite légère `ci/check.sh` réussie : évaluations Nix, actionlint, shellcheck,
  123 tests Python et parcours de signature/archive/import Nix avec une clé jetable.
- Publication simulée : fichiers de variantes et métadonnées v3 requis,
  vérification des téléchargements
  avant l’index, reprise d’une indexation échouée sans upload, conflit et erreurs
  API interdisant le nettoyage, reprise du nettoyage sans nouveau commit.
- Intégration du main actuel : assemblage v3 conservé, candidat exact vérifié,
  refus d’indexer une variante retenue après échec, récupération d’une release
  publique non indexée sans nouvel upload et détection sans GitHub Latest.
- Rétention : toutes les entrées dans les 168 heures, frontière exacte incluse,
  plusieurs publications par jour ou par commit, dernière fonctionnelle préservée
  même expirée, ancien pipeline incapable de remplacer une annonce récente.
- Test Git/Nix natif sur des dépôts temporaires locaux : main avance sans annonce,
  le consommateur verrouille toujours l’ancienne source et ses métadonnées ; un
  avancement de publish ne modifie pas le lock existant, puis une mise à jour
  sélectionne ensemble la nouvelle source, l’index et les métadonnées. Les
  alias de compatibilité peuvent être surchargés par un ancien résolveur sans
  changer la publication réellement consommée.
- GLF-OS : 91 tests Secure Boot réussis, avec vérifications du snapshot d’index,
  des hashes des manifestes, du commit exact et de la préservation du lock en échec.
- Aucun build noyau, VM, publication distante, nettoyage réel ou signature de
  production. La création effective de publish et ses règles GitHub restent
  à vérifier au déploiement, avant la migration du consommateur GLF-OS.

# Migration xone 0.6.2 — 31 décembre 2026

- Builds ciblés du paquet local réussis sur Linux 7.3.7 (stable) et 7.4.0
  (testing/latest). Neuf modules, dont xone_wired et xone_dongle, et neuf
  certificats `.ko.cer` dans chaque sortie. Vermagic vérifiée.
- `xpad` est présent comme module natif (`CONFIG_JOYSTICK_XPAD=m`) dans les
  deux noyaux ; aucune reconstruction du noyau n’a été lancée.
- Contrat Nix du catalogue évalué pour les quatre combinaisons profil/variante ;
  suite CI légère réussie, y compris les signatures avec une clé jetable.
- Évaluation du consommateur GLF-OS avec le paquet local : priorité à
  xone_wired, xpad non bloqué, xpad-noone désactivé même pour une ancienne
  configuration, firmware conservé, ancienne archive xone 0.5.8 refusée.
- Aucun test matériel, chargement de module sur l’hôte, test VM, signature de
  production ou publication effectués. Publier NIX_SB avant de déployer GLF-OS.
- Logs locaux non versionnés : `dist/xone-build/linux-7.3.7.log` et
  `dist/xone-build/linux-7.4.log`. Le lock testing de contrôle est conservé
  dans `dist/xone-build/flake.lock`.

## Rapports antérieurs

> Historique antérieur à la migration xone 0.6.2. Les résultats et commandes
> xonedo ci-dessous décrivent les anciennes versions ; cette variante a été retirée.

# Validation réelle — 22 octobre 2026

Ce compte rendu décrit les versions testées à cette date, dont NVIDIA 615.71.09.
Les pins actuels `default` et `latest` utilisent NVIDIA 620.85.02. Pour cette mise
à jour, les cinq tests de sélection des variantes passent ; la compilation complète
et le chargement sur GPU restent à valider.

## Résultats

- Build Nix réussi : noyau enrichi Linux 6.18.57, huit drivers du catalogue,
  bundle, outils glf-secureboot et UKI complète de la configuration fictive NixOS.
  Les sorties déjà disponibles dans le store ont été réutilisées ; xonedo,
  l’agrégation complète, l’image enrichie et l’UKI ont été construits pendant cette passe.
- 29 certificats de modules externes trouvés et présents dans le bundle, dont
  cinq NVIDIA 615.71.09, neuf xone et huit xonedo. Empreinte du bundle vérifiée.
- L’UKI complète passe la politique de signature (noyau, chargeur, reconstruction
  avec le stub approuvé). Noyau, systemd-boot et UKI signés avec une clé éphémère,
  signatures et contenu vérifiés ; clé supprimée après le test.
- Tests d’installation/rollback sur ESP simulée : 3 réussis. Politique de
  signature : 5 réussis. Script de signature : cas positifs et négatifs réussis.
- Trois démarrages QEMU/OVMF réussis : catalogue initial, variante xone, variante
  xonedo. Firmware Secure Boot actif, shim Rocky → systemd-boot signé → UKI signée,
  lockdown integrity actif. Module efivarfs altéré refusé avec « Key was rejected ».
- Dans chacune des deux variantes : chargement réussi de hid-fanatec,
  hid-logitech-new, hid_tmff_new, hid_xpadneo, v4l2loopback, xone_dongle et
  xone_gip_gamepad. Chaque variante utilise un arbre excluant l’autre paquet Xbox,
  mais le même noyau approuvant les huit drivers.

Le test VM utilise le vrai noyau enrichi avec un initrd minimal de test. L’UKI
NixOS complète a été construite et signée/vérifiée séparément ; son système
complet n’a pas été démarré. Aucun matériel de jeu ni GPU NVIDIA n’est émulé :
le chargement des modules testés ne prouve pas le fonctionnement des périphériques.
NVIDIA est construit et ses certificats contrôlés, pas chargé sur un vrai GPU.
L’enrôlement MOK est préparé dans le firmware de la VM, pas testé interactivement.
La CI distante, la clé persistante et les réglages GitHub n’ont pas été sollicités.
Aucun changement de démarrage de l’hôte ni modification GLF-OS.

## Artefacts locaux

- `result-validation` : image noyau enrichie.
- `result-validation-1` : bundle et manifeste des paquets approuvés.
- `result-validation-2` : outils.
- `dist/unsigned/` : UKI NixOS complète et images non signées, manifeste SHA256.
- `dist/uefi-serial.log` : premier démarrage.
- `dist/uefi-xone-serial.log`, `dist/uefi-xonedo-serial.log` : variantes testées.

SHA256 du noyau : `45cd9771c60d68d3677a08c0db2585107cef63ca286404fbce50c9a23d922920`.
SHA256 UKI complète : `af4a1fb29c425db97f54c85a86e1b68ab1df06ef43e1c0b64dfd4f1b62fe21e1`.
SHA256 modules.cer : `2e0ccbf770811974ceefe64d996b18a7f459520aa73944c21ce682b3e423e93b`.

## Reproduction

```sh
nix build "path:$PWD#kernel" "path:$PWD#certificates" "path:$PWD#boot-tools" \
  --max-jobs 1 --cores 2 --out-link result-validation
GLF_FLAKE_REF="path:$PWD" bash ci/build.sh
python3 tests/test_certificates.py result-validation-1
nix develop "path:$PWD#ci" --command python3 tests/test_boot.py
nix develop "path:$PWD#ci" --command python3 tests/test_signing_policy.py
nix develop "path:$PWD#ci" --command python3 tests/test_real_images.py dist/unsigned
nix develop "path:$PWD#vm" --command env GLF_VM_VARIANT=xone \
  python3 tests/test_uefi.py result-validation/bzImage
nix develop "path:$PWD#vm" --command env GLF_VM_VARIANT=xonedo \
  python3 tests/test_uefi.py result-validation/bzImage
```

## Correction révélée par le test

`ci/build.sh` échouait lors d’une seconde exportation : les fichiers copiés depuis
le store avaient conservé leur mode lecture seule. Les copies remplacent désormais
le fichier de destination, ce qui permet de relancer le build/export. L’export a
été relancé avec succès sur les anciens artefacts présents.

## Demarrage sans UKI

Le test `tests/test_uefi.py` accepte désormais `GLF_VM_BOOT_MODE=split`.
Il utilise une entrée systemd-boot de type 1 (`linux`, `initrd`, `options`),
un noyau EFI signé et un initrd séparé non signé. Shim Rocky et MokManager
restent inchangés ; une clé jetable est inscrite dans MOK du firmware de la VM.
Aucune clé de production ni variable EFI de l’hôte n’est utilisée.

Test réalisé avec le noyau enrichi 6.18.57 et la variante xonedo :

- Secure Boot actif (`GLF_SECURE_BOOT=1`) et lockdown `integrity` actif.
- Démarrage jusqu’à `/init` depuis l’initrd séparé.
- Chargement de Fanatec, new-lg4ff, hid-tmff2, xpadneo, v4l2loopback,
  xone_dongle et xone_gip_gamepad (les deux derniers fournis par xonedo).
- Module efivarfs altéré refusé pour signature invalide.

```sh
nix develop "path:$PWD#vm" --no-update-lock-file --command env \
  GLF_VM_BOOT_MODE=split GLF_VM_VARIANT=xonedo \
  python3 tests/test_uefi.py result-validation/bzImage
```

Journal : `dist/uefi-xonedo-split-serial.log` (non versionné).
Ce test valide le maintien de systemd-boot dans la chaîne sans UKI ; il ne
valide pas une installation GLF-OS complète ni un firmware physique.
L’initrd et les paramètres de démarrage restent non authentifiés dans ce mode.
La refonte décrite ci-dessous remplace ensuite la CI et l’installateur UKI.

Le contre-test avec `GLF_VM_CORRUPT_KERNEL=1` a également réussi : après
signature, un octet réservé de l’en-tête DOS du noyau est altéré, sans toucher
au code EFI. `sbverify` constate la signature invalide ; la VM affiche
`Security Violation` et n’exécute pas le noyau. Le délai de 60 secondes termine
l’attente du menu après rejet ; un simple délai sans message de rejet ne suffit
pas à faire réussir le test.

```sh
nix develop "path:$PWD#vm" --no-update-lock-file --command env \
  GLF_VM_BOOT_MODE=split GLF_VM_VARIANT=xonedo GLF_VM_CORRUPT_KERNEL=1 \
  python3 tests/test_uefi.py result-validation/bzImage
```

Journal : `dist/uefi-xonedo-split-rejected-serial.log` (non versionné).


## Publication centralisée et installateur v2

Implémentation locale sans UKI : build → signature du noyau et du chargeur →
archive et descripteur à hash fixe → release par branche/commit. Les originaux
Rocky sont copiés sans modification. Le workflow de demandes par poste et son
client sont retirés. Le bootstrap et les secrets de production sont inchangés.

Validations locales effectuées avec une clé jetable :

- Installation de deux générations en répertoire temporaire et retour à la première.
- Rejet d’une signature altérée avant modification des fichiers de démarrage.
- Rejet d’un noyau signé valide mais différent du noyau attendu.
- Rejet d’injections dans les paramètres et d’une politique contradictoire.
- Signature sans secrets, avec mauvaise empreinte, mauvaise clé ou contenu altéré refusée.
- Archive sans UKI ; conservation exacte de shim/MokManager et hash Nix identique
  après extraction.
- Construction réelle du paquet `pkgs/signed` via fetchzip dans une fixture
  isolée avec son certificat de test, puis vérification des signatures/contenus.

`ci/check.sh` exécute ces tests sans construire de noyau ni lancer de VM.
Aucune publication distante de cette nouvelle chaîne n’a encore été exécutée.
Le test historique à trois images n’est pas présenté comme une validation de
ce nouveau workflow. Le certificat de production n’a pas été modifié.

## Intégration multiboot — 24 octobre 2026

- Construction de `testing-refind` et `testing-boot-tools` réussie.
- `GLF_CHANNEL=testing bash ci/check.sh` dans `testing-ci` : succès ; 43 tests
  Python, évaluations des paquets et du module activé/désactivé, shellcheck,
  actionlint et signature/archive/import Nix avec clés jetables.
- VM `GLF_VM_INSTALLER=.../glf-secureboot-install`, variante xonedo : menu issu
  de deux installations réelles de fixtures 41/42 sur ESP temporaire. Une seule
  entrée GLF, sous-menu graphique, retour puis sélection de 41 réussis.
- Démarrage via shim et rEFInd signés, Secure Boot=1, lockdown integrity,
  pilotes chargés et module altéré refusé. Les chemins rEFInd utilisent les
  séparateurs EFI, y compris dans les sous-menus ; les assets sont accessibles
  aussi depuis le chemin de secours `EFI/BOOT`.
- Captures : `dist/refind-preview/02-generations.ppm` ; série :
  `dist/uefi-xonedo-refind-serial.log` (non versionnés).

Ces générations partagent le noyau/initrd de test et ne sont pas deux systèmes
GLF-OS complets. La validation sur firmware physique et le rollback complet
restent à effectuer. Aucun démarrage de l’hôte n’a été modifié.
