# Intégration GLF-OS Rising — noyau signé et initrd séparé

Ce guide décrit le raccordement à réaliser dans GLF-OS. Aucun fichier GLF-OS
n’est modifié par ce dépôt. Cible : x86_64, sans UKI et sans signature par poste.

## Organisation

La chaîne est : **firmware → shim Rocky → rEFInd ou systemd-boot signé GLF → noyau signé
GLF + initrd local**. Le noyau et le chargeur sont signés une fois dans la CI ;
les postes téléchargent la même publication. L’initrd et les paramètres de
démarrage ne sont pas authentifiés dans ce mode.

| Élément | Responsable |
| --- | --- |
| Révisions nixpkgs et nixpkgs-unstable par version | `channels-glfos` |
| Famille noyau et définitions de pilotes | NIX_SB : `pkgs/kernel/kernel.json`, `pkgs/drivers/` |
| Catalogue, définitions de pilotes, version NVIDIA | NIX_SB : `pkgs/drivers/` |
| Confiance des modules intégrée au noyau | NIX_SB : `sb.kernel` |
| Shim et MokManager avec leurs signatures originales | `sb.rocky-shim` |
| Certificat public GLF | `sb.secureboot-certificate` |
| Signature du noyau, de systemd-boot et de rEFInd | CI NIX_SB, clé privée dans GitHub |
| Choix des pilotes, matériel, initrd, services | GLF-OS et `glf-apps` |
| Mises à jour des générations | `glf-update` pilote la mise à jour et appelle `glf-secureboot-install` |
| Installation des fichiers de démarrage signés | `glf-secureboot-install`, fourni par ce dépôt |

`glf-update` est le seul updater de GLF-OS. `glf-boot` est un alias destiné à
disparaître, pas un composant distinct ; aucun raccordement ne doit en dépendre.
Ce dépôt fournit le paquet
`glf-secureboot`, dont la commande d’installation ne demande aucun jeton GitHub.
Le client `glf-secureboot-sign` et son workflow de demandes sont supprimés.

## 1. Résoudre automatiquement une publication

La CI de `main` construit les composants. La signature exige une branche
protégée, `GLF_SIGNING_ENABLED=true` et une branche autorisée dans l’environnement
`glf-signing-production` (actuellement main). Le shim Rocky n’est pas resigné.

Chaque release publique contient :

| Variante | Archive | Descripteur à épingler | Métadonnées |
| --- | --- | --- | --- |
| Stable `default` (7.3) | `glf-secureboot-default.tar.gz` | `release-default.json` | `build-default.json` |
| Stable `latest` (7.3) | `glf-secureboot-latest.tar.gz` | `release-latest.json` | `build-latest.json` |
| Testing `default` (7.3) | `glf-secureboot-testing-default.tar.gz` | `release-testing-default.json` | `build-testing-default.json` |
| Testing `latest` (amont) | `glf-secureboot-testing-latest.tar.gz` | `release-testing-latest.json` | `build-testing-latest.json` |

Chaque archive contient son noyau signé, systemd-boot, rEFInd, shim, MokManager,
le certificat GLF PEM/DER, les certificats des modules et les manifestes.
Chaque descripteur porte l'URL de son archive, `archiveHash`, le hash NAR,
la variante, le profil, la branche et le commit (format v2).
Les quatre archives partagent le commit NIX_SB et le lock des deux channels.
La release est rendue publique après les quatre builds, les quatre signatures
et l’upload des douze fichiers. La CI télécharge et vérifie ensuite ces fichiers
avant d’annoncer leur disponibilité sur `publish`.

Le tag encode la branche, le SHA source complet et une empreinte des identités
des quatre archives. `publication.json` conserve le candidat et l’état des variantes.
L’index n’annonce que des candidats dont les quatre parcours ont réussi.
La publication refuse de remplacer une release existante. `publish/index.json`
est l’autorité pour la résolution : chaque entrée associe le commit à son tag,
sa date de publication et aux SHA-256 des fichiers. Toutes les publications des
168 dernières heures sont conservées, ainsi que la dernière fonctionnelle même
plus ancienne. L’expiration concerne les fichiers distants, pas les générations
NixOS conservées localement.

## 1.1. Intégration dans le dépôt GLF-OS

Le consommateur se trouve dans
`glf-os/modules/glf-apps/glf-kernel-center`. Sa sous-flake déclare :

```nix
inputs.nix-sb-publications.url = "git+https://github.com/Xdavius/NIX_SB.git?ref=publish";
```

Cette branche contient uniquement l’index et une flake générée. Celle-ci référence
la source NIX_SB avec `flake = false`, son SHA exact sur `main` et les huit fichiers
`release-*.json` / `build-*.json` sous leur tag immuable. Elle ne contient pas les
paquets ou les sorties de la flake de développement de NIX_SB.

`resolve.py` lit un instantané de cet index, choisit la dernière annonce vérifiée,
valide les métadonnées et aligne dans un lock temporaire les sources, les huit
manifestes et le channel du profil GLF-OS. Le nouveau lock remplace l’ancien
uniquement après vérification. Il n’y a ni descripteur à recopier manuellement,
ni recherche via `/releases/latest`, ni suivi indépendant de `main` côté poste.

Depuis le checkout **glf-os** :

```sh
python3 modules/glf-apps/glf-kernel-center/resolve.py --apply
```

`glf-update` appelle déjà ce résolveur automatiquement. L’option facultative
`--source-commit SHA_COMPLET` permet de rechercher une révision encore présente
dans l’index ; le parcours normal ne demande aucun SHA manuel. Les channels
restent l’autorité pour les versions nixpkgs : le résolveur utilise leurs
révisions enregistrées par la publication sélectionnée.

L’overlay appelle ensuite `default.nix` via `callPackage`, avec le même nixpkgs
pour le noyau et ses pilotes. Les modules GLF-OS consomment les attributs
`pkgs.glf-kernel-center`, `pkgs.glf-secureboot` et les autres sorties existantes.
L’API `signedReleaseFile` des paquets reste inchangée.

Déployer ce consommateur après la première publication réussie ayant créé
`publish`. Voir [docs/CI.md](docs/CI.md) pour le protocole et la rétention.

## 1.2. Deux canaux distincts

| Version GLF-OS | Dépôt channels | Publication à utiliser |
| --- | --- | --- |
| Actuelle | `glf-os-channels` | `release-default.json` ou `release-latest.json` |
| Testing | `testing-channels` | `release-testing-default.json` ou `release-testing-latest.json` |

Les noms Git vérifiés sont `glf-os-channels.git` et `testing-channels.git`,
sous le groupe Framagit channels-glfos. Chacun fournit son couple nixpkgs et
nixpkgs-unstable. Testing n’est donc pas un synonyme de nixpkgs-unstable.

Les deux profils ont leurs propres paquets, artefacts et releases.
Les contrôles CI couvrent les deux profils. Le profil stable `current` suit
la branche `main` de `glf-os-channels`. Pour chaque version de GLF-OS, utiliser
les pins du channel correspondant et le descripteur du même profil dans
`glf-apps`. Les manifestes de publication enregistrent les révisions résolues.
Voir [les commandes CI par profil](docs/CI.md).


`sb.signed.bundle` télécharge l’archive compressée par `archiveHash` fixe,
la décompresse dans une dérivation normale et vérifie les signatures
avec le certificat épinglé dans NIX_SB. Il compare également shim et MokManager
aux originaux, et le contenu du noyau/chargeur à celui construit depuis le
nixpkgs fourni. Un overlay incompatible fait échouer la construction.

Sorties disponibles :

| Sortie | Contenu |
| --- | --- |
| `sb.signed.bundle` | Ensemble cohérent vérifié, utilisé par l’installateur |
| `sb.signed.kernel` | `bzImage` signé |
| `sb.signed.bootloader` | `share/efi/systemd-bootx64.efi` signé |
| `sb.secureboot-certificate` | `share/secureboot/GLF.pem` et `GLF.cer` |

Sans `signedReleaseFile`, `sb.signed` vaut `null` : aucun téléchargement implicite.
Les paquets de construction non signés restent utilisables pour développer et
pour la CI. Ce mécanisme n’est pas un cache binaire Nix des pilotes.

## 1.3. Module intégré Secure Boot et multiboot

Le raccordement recommandé utilise désormais [modules/multiboot.nix](modules/multiboot.nix).
Dans les sorties de `glf-apps`, exposer le module depuis la source déjà déclarée :

```nix
nixosModules.glf-secureboot = "${nix-sb-source}/modules/multiboot.nix";
```

Dans la configuration GLF-OS, importer cette sortie puis activer :

```nix
imports = [ glf-apps.nixosModules.glf-secureboot ];
glf.secureboot.enable = true;
glf.multiboot = {
  enable = true;
  makeDefault = true;
  timeout = 10;
  configurationLimit = 10;
};
```

Par défaut, le module active Secure Boot avec systemd-boot signé
(`glf.secureboot.enable = true`) et laisse rEFInd désactivé
(`glf.multiboot.enable = false`).

Le module utilise `pkgs.glf-kernel-center` fourni par l’overlay ci-dessus.
Il configure le noyau, les métadonnées par génération, les certificats et le hook
`boot.loader.external`. Les raccordements manuels des sections 3 et 4 sont une
alternative : ne pas les ajouter en doublon. Les choix de pilotes de la section 2
restent à appliquer selon le matériel. Désactiver l’ancien module multiboot et
Lanzaboote pour éviter les définitions et installateurs concurrents.

`glf-update` reste le seul updater : son installation de génération déclenche
le hook NixOS, qui régénère le menu. Une seule icône GLF ouvre la liste des
générations ; les autres OS gardent leur entrée directe. La publication choisie
doit contenir `refind_x64.efi` signé. Les anciennes archives restent utilisables
sans multiboot.

Pour revenir à systemd-boot, garder `glf.secureboot.enable = true` et passer
`glf.multiboot.enable = false`, puis installer la nouvelle configuration.
Voir [la migration multiboot](docs/MULTIBOOT.md) pour les assets repris,
les protections de l’ESP et les commandes de nettoyage.

## 2. Noyau, pilotes et NVIDIA

```nix
boot.kernelPackages = sb.kernelPackages;
boot.kernelParams = [ "module.sig_enforce=1" "lockdown=integrity" ];
boot.extraModulePackages = [ sb.drivers.hid-fanatecff sb.drivers.xone ];
services.udev.packages = [ sb.drivers.hid-fanatecff ];
```

Cet exemple sélectionne seulement Fanatec et xone. Adapter les choix de
`glf-apps` au matériel :

| Pilote | Référence |
| --- | --- |
| Fanatec | `sb.drivers.hid-fanatecff` |
| Logitech force feedback | `sb.drivers.new-lg4ff` |
| Xbox filaire et dongle | `sb.drivers.xone` |
| Xbox Bluetooth | `sb.drivers.xpadneo` |
| Périphériques Razer | `sb.drivers.openrazer` |
| Thrustmaster | `sb.drivers.hid-tmff2` |
| Thrustmaster T150 / TMX | `sb.drivers.hid-t150` |
| Caméra virtuelle | `sb.drivers.v4l2loopback` |

Installer seulement les pilotes nécessaires. `xone` 0.6.2 cohabite avec le
`xpad` natif : ne pas bloquer `xpad`, désactiver `hardware.xpad-noone` et ajouter
`softdep xpad pre: xone_wired` à la configuration modprobe. Garder la blacklist
`mt76x2u`, le firmware Xbox et les services nécessaires. Les anciens modules
NixOS `hardware.xone` doivent être adaptés à cette politique.
Retirer les dépendances concurrentes qui ajoutent une autre version du même pilote. Les noms du catalogue ne sont pas toujours ceux
de `modprobe`.

Pour le profil NVIDIA :

```nix
hardware.nvidia.package = sb.nvidia;
hardware.nvidia.open = true;
```

Autoriser NVIDIA non libre dans la politique nixpkgs existante. Conserver PRIME,
modesetting et gestion d’énergie. La version vient de NIX_SB ; ne pas ajouter
une seconde version des modules NVIDIA. Les anciens GPU incompatibles avec les
modules ouverts exigent un profil distinct qui n’est pas fourni ici.

## 3. Métadonnées de chaque génération

Le noyau de base reste `sb.kernelPackages.kernel` pour construire les modules
et l’initrd. Le noyau enrichi `sb.kernel` sert à vérifier la publication signée.
Supprimer le raccordement UKI de production et produire ces métadonnées v2 :

```nix
let
  metadata = pkgs.writeText "glf-secureboot.json" (builtins.toJSON {
    version = 2;
    signedBundle = "${sb.signed.bundle}";
    kernel = "${sb.kernel}/bzImage";
    initrd = "${config.system.build.initialRamdisk}/${config.system.boot.loader.initrdFile}";
    kernelParams = config.boot.kernelParams;
  });
in {
  system.systemBuilderCommands = ''
    ln -s ${metadata} "$out/glf-secureboot.json"
  '';
}
```

La génération doit aussi contenir `init`. L’installateur ajoute lui-même
`init=GENERATION/init`. Les paramètres doivent permettre de retrouver le système
racine. La configuration NixOS consommatrice choisit les paramètres de sécurité ;
l’installateur ne force ni `module.sig_enforce` ni `lockdown`. Le module multiboot
fourni conserve ces deux protections par défaut. L’initrd séparé et la ligne de
commande ne sont pas authentifiés dans ce mode sans UKI.
Ne pas fournir un second `init=`. Le bundle est référencé par la génération,
ce qui conserve sa version lors d’un retour arrière.

## 4. Raccordement à glf-update

La publication NIX_SB avance `publish` une fois les quatre archives et leurs
métadonnées publiées puis vérifiées. Pendant un build ou en cas d’échec, l’index
continue de désigner la publication fonctionnelle précédente. `glf-update`
appelle le résolveur GLF-OS pour aligner automatiquement sources, artefacts et
channels dans le lock, sans modification manuelle de la configuration utilisateur.

```nix
environment.systemPackages = [ sb.boot-tools ];
environment.etc."secureboot/GLF.pem".source =
  "${sb.secureboot-certificate}/share/secureboot/GLF.pem";
environment.etc."secureboot/GLF.cer".source =
  "${sb.secureboot-certificate}/share/secureboot/GLF.cer";
environment.etc."secureboot/install.json".text = builtins.toJSON {
  esp = "/boot"; # point de montage FAT réel de l’ESP
  certificate = "${sb.secureboot-certificate}/share/secureboot/GLF.pem";
  certificateDer = "${sb.secureboot-certificate}/share/secureboot/GLF.cer";
  timeout = "5";
  canTouchEfiVariables = false; # adapter à la politique d’installation
};
```

`glf-update` construit la génération cible, puis appelle l’installateur avec les
outils et la configuration de cette génération. Il propage toute erreur et ne
déclare la mise à jour prête au démarrage qu’après succès :

```sh
glf-secureboot-install --config /chemin/config-generation/install.json "$generation"
```

Le chemin du JSON dans cet exemple est à raccorder à l’outil de mise à jour ;
`/etc/secureboot/install.json` désigne celui du système actif, pas nécessairement
celui d’une nouvelle génération. N’annoncer le démarrage disponible qu’après
succès. Ne pas lancer l’installateur standard systemd-boot/GRUB ensuite : il
pourrait remplacer les binaires signés. Le hook NixOS exact dépend du code GLF-OS.

L’installateur vérifie les deux signatures et la correspondance du noyau avant
les copies, puis installe :

- `EFI/GLF/generations/ID/kernel.efi` et `initrd` ;
- une entrée de type 1 dans `loader/entries/glf-ID.conf` ;
- shim et MokManager dans `EFI/GLF` et le chemin de secours `EFI/BOOT` ;
- systemd-boot signé sous `grubx64.efi`, nom attendu par shim ;
- le choix par défaut dans `loader/loader.conf`.

Avec `canTouchEfiVariables=false`, prévoir le chemin de secours UEFI ou une
entrée existante vers shim. Avec `true`, l’outil crée l’entrée GLF si nécessaire
et sélectionne la génération via bootctl. Garder ensemble les générations Nix,
leurs closures et les fichiers ESP nécessaires au rollback. Aucun nettoyage
automatique ni transaction globale contre une coupure pendant les copies.

## 5. Enrôlement et confiance

Enrôler une fois `GLF.cer` via MOK sur chaque machine. Son empreinte SHA256 :

```text
63:3F:DE:4E:91:1D:10:02:BB:D5:8B:39:45:D0:2B:C4:3F:1B:84:0E:6F:0D:5C:95:3B:57:3E:77:A6:56:BF:BF
```

Depuis Linux, `mokutil --import /etc/secureboot/GLF.cer` prépare la demande ;
confirmer dans MokManager au redémarrage **via shim**, puis vérifier avec
`mokutil --test-key /etc/secureboot/GLF.cer`. Le firmware doit accepter le shim
Rocky et ne pas le révoquer. Le binaire shim n’est jamais modifié pour y ajouter
GLF : cette confiance vient de MOK. La clé privée reste dans la CI.

La sortie historique `enrollment` de la flake reste un support **de test** avec
GLF-TEST : ne pas la distribuer comme support de production. Utiliser les
binaires de `rocky-shim` et le certificat de `secureboot-certificate` pour
préparer le support de production GLF-OS.

## 6. Mise à jour et validation

NIX_SB surveille les deux channels chaque jour a 05:23 UTC via
`secureboot-release.yml`. Les revisions des channels sont resolues au lancement, sans lock
versionne dans NIX_SB. Un changement de channel déclenche automatiquement les
controles, la construction et la publication, sans PR. Le lock temporaire est
conserve dans l’archive de la release.
Voir [la configuration et les conditions d'activation](docs/CI.md#channels-mouvants-sans-lock-versionne).

Pour chaque version GLF-OS : branche NIX_SB protégée et autorisée dans
l’environnement de signature. Publier après la CI, puis mettre à jour ensemble
les révisions de channels, le commit source résolu pour `glf-apps` et le
descripteur `release-*.json` qui correspond au profil et à la variante. Aucun poste ne déclenche de
signature. Les anciens descripteurs restent utilisables tant que leurs releases
et les sources Nix restent disponibles.

Le démarrage sans UKI a été validé en VM avec Secure Boot actif, pilotes chargés,
rejet d’un module altéré et rejet d’un noyau altéré. Les tests de l’installateur
utilisent une clé jetable et un dossier temporaire. Il reste à valider la première
publication distante, le raccordement GLF-OS et le matériel réel, notamment
NVIDIA, les périphériques de jeu et l’enrôlement firmware.

Voir [VALIDATION](docs/VALIDATION.md), [CI](docs/CI.md) et
[signature centralisée](docs/SIGNING-SERVICE.md).

## Informations du menu de demarrage

L'installateur lit le libelle de la generation cible dans `boot.json`
(`org.nixos.bootspec.v1.label`, qui contient normalement les versions GLF-OS et
du noyau). Il retrouve son numero et sa date dans les liens locaux
`/nix/var/nix/profiles/system-N-link`, y compris lors d'un rollback.
Le menu affiche `GLF-OS` et une description `Generation N <libelle>, built on AAAA-MM-JJ`.
Si plusieurs numeros designent la meme fermeture, le plus grand est affiche.
Sans profil correspondant, seul le libelle est affiche ; sans bootspec exploitable,
le nom de la fermeture sert de secours. Aucun numero ni date n'est invente.
Les identifiants des fichiers d'entree et les chemins du noyau/initrd restent stables.
Aucune nouvelle metadonnee GLF-OS n'est requise. Les entrees existantes sont
actualisees quand leur generation est reinstallee par le hook.

Pour GLF-OS, le libelle est reconstruit avec `VERSION_CODENAME` du fichier
`etc/os-release` de la generation cible et la version Linux du bootspec.
Le nom de code NixOS (par exemple Zokor) n'est ainsi pas affiche ; le nom de
version GLF (par exemple Rising) est conserve, y compris lors d'un rollback.
Sans ces informations, le libelle du bootspec reste le secours.

## Contrat de l’installateur 0.5.0

`sb.boot-tools.glfInstallerApi = 1` annonce la prise en charge native de la
migration EFI et de la politique noyau du consommateur. GLF-OS peut utiliser ce
paquet directement, sans appliquer ses anciens patches. Ce marqueur doit être
lu sur le paquet issu du commit de la release signée, pas sur la tête de main.

L’installateur copie `certificateDer` dans `EFI/GLF/GLF.cer` pour l’enrôlement
manuel MokManager. Pour les anciennes configurations JSON, le chemin par défaut
est celui du certificat PEM avec l’extension `.cer`. Un certificat absent est
refusé avant toute écriture sur l’ESP. Aucune clé privée n’est distribuée.

La gestion firmware accepte les chemins `File(...)` et les chemins EFI nus.
Elle réutilise l’entrée de la même ESP, l’active si nécessaire et conserve les
entrées des autres systèmes. En multiboot, `makeDefault = false` préserve leur
ordre. En mode systemd-boot seul, le shim GLF devient l’entrée par défaut.
Un `BootNext` vers systemd-boot direct sur cette ESP, ou vers une entrée GLF
obsolète supprimée par l’installateur, est redirigé vers le shim sélectionné.
Les choix Windows, récupération et autres disques sont conservés. Toutes les
écritures firmware restent conditionnées par `canTouchEfiVariables`.


## Choix entre le noyau par défaut et latest

La release commune regroupe deux variantes par profil. Le stable utilise
Linux 7.3 et NVIDIA 620.85.02 pour ses deux variantes. `testing/default` épingle
la famille Linux 7.3 et NVIDIA 620.85.02. `testing/latest` suit
`linuxPackages_latest` et `nvidiaPackages.latest` du nixpkgs testing.

Le futur sélecteur GLF-OS doit fournir le choix au packageSet entier :

```nix
sb = pkgs.callPackage sourceNixSb {
  kernelVariant = "latest"; # ou "default", valeur par défaut
  channelProfile = "current"; # ou "testing" selon le canal GLF-OS
  signedReleaseFile = ./secureboot-release-latest.json;
};
```

Le descripteur doit correspondre à la variante choisie dans la release commune, avec le
même profil et les mêmes pins channels. Les nouvelles releases indiquent
`kernelVariant` dans leur descripteur et leur manifeste ; le consommateur
refuse un profil explicite ou une variante incompatible. Si `channelProfile`
est omis, il reprend le profil du descripteur signé. Les anciens descripteurs sans ce champ
restent associés à `default`.

Utiliser `sb.kernelPackages` pour le noyau de base et tous les drivers,
et `sb.signed.kernel` pour l'image signée. Ne pas mélanger les drivers de
l'autre variante. Le module multiboot reçoit ce même packageSet ; `glf-update`
reste responsable de l'installation de la génération construite.
Aucun sélecteur GLF-OS n'est ajouté par ce dépôt.

Sorties internes du profil stable : `kernel` et `latest-kernel`. Les sorties
testing portent le préfixe `testing-`. Pour les scripts CI, choisir
`GLF_CHANNEL=current` ou `GLF_CHANNEL=testing`, et `GLF_KERNEL_VARIANT=latest`
pour la seconde variante. Le tag commun porte le préfixe
`secureboot-bundle-`. Les descripteurs testing sont `release-testing-default.json`
et `release-testing-latest.json`. La rétention conserve les publications des 168 dernières heures et la dernière fonctionnelle.
Les anciens tags et descripteurs restent utilisables tant que leurs releases
sont conservées ; leurs fichiers ne sont pas remplacés.


Le workflow de diagnostic `kernel-regressions.yml` conserve les logs de
compilation de `testing/latest`.
