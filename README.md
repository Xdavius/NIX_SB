# NIX_SB — noyau et drivers GLF

La branche par défaut **main** porte la version GLF-OS actuelle, **Rising**.
La CI couvre deux profils. `current` suit le channel stable `main` du dépôt
`glf-os-channels`. `testing` suit `testing-channels`. Les deux profils sont
requis pour fusionner et publient ensemble dans une seule release GitHub à tag unique.
La CI annonce les publications vérifiées sur la branche indépendante **publish**.
Son index conserve toutes les publications des 168 dernières heures ainsi que
la dernière fonctionnelle, même plus ancienne.

Ce dépôt centralise le choix du noyau nixpkgs, les définitions des drivers GLF,
le catalogue de confiance et les outils de signature Secure Boot.

- `pkgs/kernel/kernel.json` et `pkgs/drivers/nvidia/version.json` définissent
  les variantes `default` et `latest` séparément pour chaque profil.
- `flake.lock` est temporaire en local et en CI. Les révisions nixpkgs
  viennent des channels GLF-OS.
- `pkgs/drivers/catalogue.json` répertorie neuf drivers approuvés, dont xone 0.6.2
  empaqueté localement, xpadneo et openrazer.
- `pkgs/drivers/hid-fanatecff` et `new-lg4ff` : vos définitions désormais maintenues ici.
- `pkgs/kernel` : sélection du noyau et production de son image enrichie des certificats.
- `modules/multiboot.nix` : intégration NixOS, menu rEFInd GLF et générations en sous-menu ([guide](docs/MULTIBOOT.md)).
- `pkgs/boot-tools` et `.github/workflows` : installation sans UKI, publication signée et bootstrap de clé.

```nix
sb = pkgs.callPackage sourceNixSb {};
# sb.kernelPackages : noyau de base et ensemble de compilation des modules
# sb.kernel : image enrichie avant signature
# sb.drivers, sb.nvidia, sb.modulesTree, sb.certificates, sb.boot-tools, sb.rocky-shim
```

GLF-OS conserve les révisions nixpkgs et unstable définies par `channels-glfos`.
La sous-flake `glf-apps/glf-kernel-center` consomme l’index de `publish`,
qui fixe ensemble la source (`flake = false`) et ses métadonnées signées. Elle
expose les paquets via `callPackage`, sans consommer la flake de développement. La CI suit
le socle de chacun des deux dépôts channels.
Voir [docs/usage.md](docs/usage.md) et [integration-glfos.md](integration-glfos.md).

Les deux drivers GLF sont des définitions locales qui récupèrent leurs sources
amont à version/hash fixes. Il n’y a plus de sous-flake ni de synchronisation avec
les anciens dépôts de packaging. Une modification noyau/driver se fait ici.
Aucun fichier GLF-OS ni ancien dépôt de driver n’est modifié automatiquement.

## Choisir la variante dans GLF-OS

Dans `/etc/nixos/customConfig/default.nix`, ajouter cette option à l’intérieur
du bloc de configuration existant :

```nix
glf.boot.kernelVariant = "latest";
```

Appliquer avec `glf-update`, puis redémarrer. Pour revenir à `default`, remplacer
`"latest"` par `"default"` ou retirer cette option : `default` est le choix par défaut.

| Canal | Variante | Famille du noyau | NVIDIA |
| --- | --- | --- | --- |
| Stable (`current`) | `default` | Linux 7.3 | 620.85.02 |
| Stable (`current`) | `latest` | Linux 7.3 | 620.85.02 |
| `testing` | `default` | Linux 7.3 | 620.85.02 |
| `testing` | `latest` | `linuxPackages_latest` | `nvidiaPackages.latest` |

Le choix sélectionne ensemble le noyau signé et ses pilotes pour le canal
GLF-OS installé. Les correctifs de Linux 7.3 suivent le
nixpkgs du canal correspondant.

## Vérifications légères

```sh
nix flake update --flake "path:$PWD" --refresh
nix flake check "path:$PWD" --no-build --no-update-lock-file
python3 -m unittest discover -s tests -p test_catalogue.py
```

Pas de build noyau ni de VM dans ces contrôles. La CI publie le noyau et le
chargeur signés pour un commit et un état donné des deux channels. Chaque poste conserve un initrd séparé.
Les sorties UKI/enrollment historiques restent des fixtures de test.

Voir [le guide GLF-OS](integration-glfos.md) pour épingler une publication via
`signedReleaseFile` et utiliser `sb.signed.bundle`, `sb.signed.kernel` et
`sb.signed.bootloader`. Aucun jeton de signature sur les postes.

Documentation : [drivers](docs/drivers.md), [architecture](docs/architecture.md),
[signature](docs/SIGNING-SERVICE.md), [CI](docs/CI.md).

Le workflow de diagnostic `kernel-regressions.yml` compile aussi
`testing/latest` et conserve les versions et les logs de build.
