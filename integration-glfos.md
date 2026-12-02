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

## 1. Épingler une publication

La CI de chaque branche construit les composants. La signature exige une branche
protégée, `GLF_SIGNING_ENABLED=true` et une branche autorisée dans l’environnement
`glf-signing-production` (actuellement main). Le shim Rocky n’est pas resigné.

Chaque release publique contient :

| Variante | Archive | Descripteur à épingler | Métadonnées |
| --- | --- | --- | --- |
| `default` (6.18) | `glf-secureboot-default.tar.gz` | `release-default.json` | `build-default.json` |
| `latest` (7.2) | `glf-secureboot-latest.tar.gz` | `release-latest.json` | `build-latest.json` |

Chaque archive contient son noyau signé, systemd-boot, rEFInd, shim, MokManager,
le certificat GLF PEM/DER, les certificats des modules et les manifestes.
Chaque descripteur porte l'URL de son archive, `archiveHash`, le hash NAR,
la variante, le profil, la branche et le commit (format v2).
Les deux noyaux partagent le même commit et exactement les mêmes pins channels.
La release n'est rendue publique et marquée « Latest » qu'après les deux builds,
les deux signatures et l'upload des six fichiers. Aucune release partielle.

Le tag contient le profil, le hash du nom de branche, le commit complet et
l’empreinte des revisions du channel. La publication
refuse de remplacer une release existante. Le descripteur et son hash sont à
approuver dans GLF-OS ; ne pas récupérer implicitement une URL `latest` à chaque
évaluation. Apres chaque publication reussie, seules les 7 dernieres releases Secure Boot
publiees sont conservees au total, avec suppression des anciennes releases,
assets et tags. Cette limite est distincte des sept jours de retention des
artefacts temporaires Actions.

## 1.1. Source référencée exclusivement dans glf-apps

[channels-glfos](https://framagit.org/gaming-linux-fr/glf-os/channels-glfos)
est l’autorité pour les révisions `nixpkgs` et `nixpkgs-unstable` de chaque version.
GLF-OS conserve ses entrées `glf-channels` et leurs `follows` existants. **Ne pas
ajouter de dépendance à la flake NIX_SB ni de `nixpkgs.follows = "nix-sb/nixpkgs"`.**
La flake de ce dépôt reste un outil interne de construction et de test.

Dans `modules/glf-apps/flake.nix`, ajouter seulement une source :

```nix
inputs.nix-sb-source = {
  url = "git+https://github.com/Xdavius/NIX_SB.git?ref=main";
  flake = false;
};
```

Le lock qui résout la sous-flake `glf-apps` fixe le commit source. Après publication,
choisir `release-default.json` ou `release-latest.json`, puis versionner ce
descripteur sous le nom local `release.json` dans `modules/glf-apps/secureboot/release.json` et
épingler le même commit que `release.json.commit`. Les revisions exactes des channels utilisees sont disponibles dans `build-default.json` ou `build-latest.json`
et le lock temporaire inclus dans l’archive de la release.

Dans l’overlay existant de `glf-apps`, ajouter les attributs suivants en rendant
`nix-sb-source` accessible depuis les arguments `outputs` de la sous-flake :

```nix
# Fragment à intégrer à l’overlay existant, pas une seconde flake GLF-OS.
overlay = final: prev:
  let
    sb = prev.callPackage nix-sb-source {
      pkgs = prev;
      signedReleaseFile = ./secureboot/release.json;
    };
  in {
    glf-kernel-center = sb;
    glf-secureboot = sb.boot-tools;
    glf-secureboot-certificate = sb.secureboot-certificate;
    glf-kernel-signed = sb.signed.kernel;
    glf-bootloader-signed = sb.signed.bootloader;
    glf-rocky-shim = sb.rocky-shim;
    # Remplacent les deux définitions existantes dans cet overlay :
    new-lg4ff = sb.drivers.new-lg4ff;
    hid-fanatek = sb.drivers.hid-fanatecff;
  };
```

Ici `prev` est l’ensemble nixpkgs déjà choisi par GLF-OS via ses channels.
L’agrégateur `default.nix` ne lit ni n’évalue la flake ou le lock de NIX_SB :
il appelle les paquets locaux avec l’ensemble fourni. Utiliser le même ensemble
pour le noyau, les pilotes et systemd ; ne pas les répartir entre stable et
unstable sans politique explicite commune à la CI. Si le socle noyau doit venir
d’unstable, fournir cet ensemble issu de channels dans `glf-apps` et utiliser
exactement le même dans NIX_SB.

Les modules GLF-OS consomment ensuite l’overlay, sans connaître la source NIX_SB :

```nix
{ config, pkgs, ... }:
let
  sb = pkgs.glf-kernel-center;
in {
  # Sections suivantes à intégrer ici.
}
```

`glf-kernel-center` est un ensemble de paquets : ne pas l’ajouter à
`environment.systemPackages` ni aux sorties `packages` qui exigent une dérivation.
Les attributs individuels tels que `glf-secureboot` sont des dérivations.
Supprimer les anciens inputs Fanatec/new-lg4ff seulement après migration de leurs
usages vers ces références communes.

## 1.2. Deux canaux distincts

| Version GLF-OS | Dépôt channels | Publication à utiliser |
| --- | --- | --- |
| Actuelle | `glf-os-channels` | `release.json` avec `profile = "current"` |
| Testing | `testing-channels` | `release.json` avec `profile = "testing"` |

Les noms Git vérifiés sont `glf-os-channels.git` et `testing-channels.git`,
sous le groupe Framagit channels-glfos. Chacun fournit son couple nixpkgs et
nixpkgs-unstable. Testing n’est donc pas un synonyme de nixpkgs-unstable.

Les deux profils ont leurs propres paquets, artefacts et releases.
Temporairement, seule la CI testing est exécutée et requise pour fusionner :
current est signalé indisponible et ne produit aucun artefact ni release. Dans GLF-OS, conserver les
channels correspondant à la variante installée et choisir le descripteur du
même profil dans glf-apps. Le commit source NIX_SB peut être commun aux deux,
mais les publications signées ne sont pas interchangeables.

La CI utilise le nixpkgs de chaque profil pour noyau, pilotes et chargeur.
Les derniers pins documentés avant le passage aux channels mouvants étaient :

- current : channels `dc9d3bd`, nixpkgs `26f4107`, unstable `55bfb4d` ;
- testing : channels `dbb24ff`, nixpkgs `02c087f`, unstable `9fbb54b`.

Le profil current reste bloqué : ses deux pins fournissent 6.18.56 sans
rebuildImage. Le socle testing fournit 6.18.57 avec rebuildImage et son évaluation
réussit. Une mise à jour du channel actuel ou un rétroportage reste nécessaire
pour sa publication ; la CI n’utilise pas testing à sa place. Aucun dépôt
channels n’a été modifié. Voir [les commandes CI par profil](docs/CI.md).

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
boot.extraModulePackages = [ sb.drivers.hid-fanatecff sb.drivers.xonedo ];
services.udev.packages = [ sb.drivers.hid-fanatecff ];
```

Cet exemple sélectionne seulement Fanatec et xonedo. Adapter les choix de
`glf-apps` au matériel :

| Pilote | Référence |
| --- | --- |
| Fanatec | `sb.drivers.hid-fanatecff` |
| Logitech force feedback | `sb.drivers.new-lg4ff` |
| Xbox xone ou xonedo | `sb.drivers.xone` **ou** `sb.drivers.xonedo` |
| Xbox Bluetooth | `sb.drivers.xpadneo` |
| xpad sans Xbox One | `sb.drivers.xpad-noone` |
| Périphériques Razer | `sb.drivers.openrazer` |
| Thrustmaster | `sb.drivers.hid-tmff2` |
| Caméra virtuelle | `sb.drivers.v4l2loopback` |

Ne pas installer tout le catalogue : xone et xonedo sont des alternatives avec
les mêmes noms de modules. Conserver les règles udev, firmwares, services et
blacklists nécessaires ; retirer les dépendances concurrentes qui ajoutent une
autre version du même pilote. Les noms du catalogue ne sont pas toujours ceux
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

La publication NIX_SB marque explicitement la nouvelle release « Latest » une
fois tous ses fichiers téléversés. Si ce statut pointe encore vers une ancienne
release, la correction se fait côté publication NIX_SB. Pour les postes déjà
intégrés, il suffit ensuite de lancer `glf-update` ; aucun changement manuel de
configuration utilisateur n’est nécessaire. Cela ne remplace pas l’épinglage du
descripteur utilisé lors de l’évaluation Nix.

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
versionne dans NIX_SB. Un changement testing declenche automatiquement les
controles, la construction et la publication, sans PR. Le lock temporaire est
conserve dans l’archive de la release.
La surveillance ne reactive pas current et ne modifie pas les locks GLF-OS.
Voir [la configuration et les conditions d'activation](docs/CI.md#channels-mouvants-sans-lock-versionne).

Pour chaque version GLF-OS : branche NIX_SB protégée et autorisée dans
l’environnement de signature. Publier après la CI, puis mettre à jour ensemble
les révisions de channels, le commit source résolu pour `glf-apps` et le
descripteur `release-default.json` ou `release-latest.json`. Aucun poste ne déclenche de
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

NIX_SB publie deux variantes dans une même release testing. `default` conserve
la famille de `pkgs/kernel/kernel.json` (`linuxPackages_6_18`) ; `latest` utilise
`linuxPackages_7_3` fourni par le même nixpkgs GLF. Les versions correctives
des noyaux suivent le channel. Les deux variantes utilisent NVIDIA 620.85.02,
avec les mêmes cinq hashes définis dans `pkgs/drivers/nvidia/version.json`.

Le futur sélecteur GLF-OS doit fournir le choix au packageSet entier :

```nix
sb = pkgs.callPackage sourceNixSb {
  kernelVariant = "latest"; # ou "default", valeur par défaut
  signedReleaseFile = ./secureboot-release-latest.json;
};
```

Le descripteur doit correspondre à la variante choisie dans la release commune, avec le
même profil et les mêmes pins channels. Les nouvelles releases indiquent
`kernelVariant` dans leur descripteur et leur manifeste ; le consommateur
refuse une variante incompatible. Les anciens descripteurs sans ce champ
restent associés à `default`.

Utiliser `sb.kernelPackages` pour le noyau de base et tous les drivers,
et `sb.signed.kernel` pour l'image signée. Ne pas mélanger les drivers de
l'autre variante. Le module multiboot reçoit ce même packageSet ; `glf-update`
reste responsable de l'installation de la génération construite.
Aucun sélecteur GLF-OS n'est ajouté par ce dépôt.

Sorties internes : `testing-kernel` et `testing-latest-kernel`, avec leurs
certificats, drivers et contrôles respectifs. Pour les scripts CI, utiliser
`GLF_CHANNEL=testing GLF_KERNEL_VARIANT=latest`. Les deux variantes sont
obligatoires dans la CI ; current reste explicitement indisponible.
Le tag commun porte le préfixe `secureboot-testing-bundle-` ;
la rétention conserve sept releases au total, chacune avec les deux variantes.
Les anciens tags et descripteurs restent utilisables tant que leurs releases
sont conservées ; leurs fichiers ne sont pas remplacés.


Le vrai `linuxPackages_latest` est suivi par `upstream-latest` dans le même
fichier JSON. Le workflow séparé `kernel-regressions.yml` construit le noyau
et tous les drivers chaque jour, sur demande et lors des changements concernés.
Son résultat et ses logs permettent de repérer les régressions et leur correction.
Il n'est pas requis par `validate` et ne bloque pas la release commune des deux variantes.
Cette variante n'a ni release signée ni descripteur à sélectionner dans GLF-OS.
