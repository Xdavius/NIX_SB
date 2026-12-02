# NIX_SB — noyau et drivers GLF

La branche par défaut **main** porte la version GLF-OS actuelle, **Rising**.
Deux profils sont définis : current (glf-os-channels) et testing (testing-channels).
Temporairement, seul testing est construit et publié ; current est explicitement
indisponible et non bloquant pour la fusion. Les contrôles testing restent obligatoires.

Ce dépôt centralise le choix du noyau nixpkgs, les définitions des drivers GLF,
le catalogue de confiance et les outils de signature Secure Boot.

- Deux variantes testing sont construites et publiées : `default` (famille de
  `pkgs/kernel/kernel.json`) et `latest` (famille `linuxPackages_7_3` du même channel).
  Une seule release GitHub « Latest » contient les deux archives et leurs descripteurs.
- `pkgs/kernel/kernel.json` : familles nixpkgs des variantes publiées `default` et `latest`,
  plus `upstream-latest` réservé aux tests de régression.
- `flake.lock` : fichier local/CI temporaire, ignore par Git ; les versions viennent des channels GLF-OS.
- `pkgs/drivers/catalogue.json` : dix drivers approuvés, dont xonedo, xpad-noone et openrazer.
- `pkgs/drivers/nvidia/version.json` : version NVIDIA et hashes définis par variante, choisis manuellement ; `default` et `latest` sont alignés sur 620.85.02.
  L’entrée `upstream-latest` référence `nvidiaPackages.latest` du channel résolu, sans hashes locaux.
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
La sous-flake `glf-apps` référence ce dépôt avec `flake = false` et expose ses
paquets via `callPackage`, sans consommer ses sorties de flake. La CI suit
le socle de chacun des deux dépôts channels. Current reste incompatible avec
`rebuildImage` ; testing fournit le mécanisme requis. Aucun mélange des profils.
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

| Option      | Famille du noyau | Version NVIDIA définie dans NIX_SB |
| ----------- | ---------------- | ---------------------------------- |
| `"default"` | Linux 6.18       | 620.85.02                          |
| `"latest"`  | Linux 7.3        | 620.85.02                          |

Le choix sélectionne ensemble le noyau signé et ses pilotes de la même publication.
Les familles et versions sont définies dans `pkgs/kernel/kernel.json` et
`pkgs/drivers/nvidia/version.json` ; elles pourront évoluer lors des mises à jour.
L’option ne change pas le channel GLF-OS. `upstream-latest` sert uniquement aux
tests de régression et n’est pas une valeur proposée dans `customConfig`.

## Vérifications légères

```sh
nix flake update --flake "path:$PWD" --refresh
nix flake check "path:$PWD" --no-build --no-update-lock-file
python3 -m unittest discover -s tests -p test_catalogue.py
```

Pas de build noyau ni de VM dans ces contrôles. La CI publie le noyau et le
chargeur signés une fois par commit. Chaque poste conserve un initrd séparé.
Les sorties UKI/enrollment historiques restent des fixtures de test.

Voir [le guide GLF-OS](integration-glfos.md) pour épingler une publication via
`signedReleaseFile` et utiliser `sb.signed.bundle`, `sb.signed.kernel` et
`sb.signed.bootloader`. Aucun jeton de signature sur les postes.

Documentation : [drivers](docs/drivers.md), [architecture](docs/architecture.md),
[signature](docs/SIGNING-SERVICE.md), [CI](docs/CI.md).

Le workflow indépendant `kernel-regressions.yml` construit quotidiennement le vrai
`linuxPackages_latest`, son image enrichie et tous les drivers du catalogue.
Un échec reste visible dans Actions avec les logs, sans bloquer les releases
6.18/7.3. Il ne signe et ne publie aucun composant. Le gel sur 7.3 concerne
la famille du noyau ; ses versions correctives continuent de suivre le channel.
