# Centre de drivers GLF

NIX_SB maintient directement vos définitions Fanatec et new-lg4ff, rapatriées
sans modification fonctionnelle des sources GLF précédemment verrouillées :

- hid-fanatecff : commit 9568d44d48cc7a6bc8d5be276ddbf394e9f65ff4 du dépôt GLF.
- new-lg4ff : commit 34b71eff7f73916c7b87dd89864215104766998d du dépôt GLF.

Le code des drivers est récupéré en amont par ces définitions, avec révision et
hash fixes. Les anciens dépôts de packaging ne sont plus des dépendances.

## Catalogue

```json
{
  "hid-fanatecff": { "path": "./hid-fanatecff" },
  "new-lg4ff": { "path": "./new-lg4ff" }
}
```

`path` charge une définition locale via le `callPackage` du noyau sélectionné.
Il est relatif au catalogue, commence par `./` et ne contient pas `..`.
Pour un driver nixpkgs, ajouter par exemple `"xpadneo": { "package": "xpadneo" }`.
`package` sélectionne un attribut de `kernelPackages` ; les attributs imbriqués
sont possibles avec des points. Chaque entrée doit contenir exactement un champ.

Pour ajouter un driver GLF, créer son dossier/default.nix et son entrée `path`.
Pour modifier une version, éditer directement la définition ici. Préserver
l’installation Kbuild, kmodigest et les certificats `.ko.cer`.
Les champs `git` et `input` ne sont plus pris en charge.

Tout le catalogue alimente la confiance du noyau. L’activation sur un poste reste
séparée. Après revue et contrôles légers, prévoir le build et la validation de
chargement avant déploiement. Aucun workflow ne modifie automatiquement les
versions ni ne fusionne des changements de driver.

## Catalogue GLF-OS et NVIDIA

Catalogue approuvé, issu du relevé GLF-OS `develop` et des ajouts demandés :

| Driver externe | Définition ici | Utilisation GLF-OS |
| --- | --- | --- |
| hid-fanatecff | locale | volants Fanatec |
| new-lg4ff | locale | volants Logitech |
| hid-tmff2 | nixpkgs | volants Thrustmaster |
| hid-t150 | nixpkgs | volants Thrustmaster T150 et TMX |
| xone | locale, version 0.6.2 | manettes Xbox filaires et dongle Wireless |
| xpadneo | nixpkgs | manettes Xbox Bluetooth |
| openrazer | nixpkgs | périphériques Razer |
| v4l2loopback | nixpkgs avec DEPMOD=true | caméra virtuelle OBS |
| nvidia-open | pin local, sauf testing/latest qui suit nixpkgs | GPU NVIDIA, open=true |

Les pilotes natifs (amdgpu, i915, ntsync, etc.) sont déjà dans l’arbre du noyau.
ZFS n’est pas activé dans le checkout GLF-OS relevé.
Les firmwares, pilotes d’impression et outils utilisateurs ne sont pas des
modules externes à ajouter au bundle de certificats. Leur activation reste côté
système (par exemple le firmware du dongle Xbox fourni par hardware.xone).

`pkgs/drivers/nvidia/version.json` sépare les pins par profil et variante.
`current/default`, `current/latest` et `testing/default` utilisent NVIDIA
620.85.02 avec leurs cinq hashes via `nvidiaPackages.mkDriver`.
`testing/latest` sélectionne `kernelPackages.nvidiaPackages.latest` dans
le nixpkgs testing résolu par le lock.
`sb.nvidia` fournit le paquet complet pour `hardware.nvidia.package` ;
`sb.drivers.nvidia-open` est exactement `sb.nvidia.open`, inclus dans la confiance.
Modifier uniquement l’entrée de la variante souhaitée dans ce JSON. Aucun paquet propriétaire de
modules NVIDIA n’est approuvé par ce catalogue : le mode choisi est open=true.

Le paquet complet inclut des composants non libres. La flake les autorise
uniquement pour les paquets dont le nom commence par nvidia. Un consommateur
via callPackage doit configurer son nixpkgs en conséquence. L’évaluation ne
valide pas le téléchargement des sources, la compilation ni le matériel.

Ce catalogue approuve neuf drivers ; il n’impose pas de tous les activer.
La fixture de test les agrège tous pour vérifier la cohérence des certificats.

`hid-t150` réutilise `kernelPackages.hid-t150` pour chaque profil et variante,
avec les sources et la version du nixpkgs du channel. Le pilote des volants
Thrustmaster T150 et TMX rejoint l’arbre de modules et la collecte des certificats.
Son activation et la configuration du volant restent du ressort du consommateur.

## xone 0.6.2 et xpad natif

`pkgs/drivers/xone/default.nix` épingle la release officielle
[dlundqvist/xone v0.6.2](https://github.com/dlundqvist/xone/releases/tag/v0.6.2)
et son hash. Ce paquet local remplace `kernelPackages.xone` du channel pour les
quatre combinaisons stable/testing et default/latest. Il comprend le transport
filaire et le dongle, utilise Kbuild et conserve les certificats `.ko.cer`.
Aucun script DKMS, téléchargement de firmware ou changement modprobe n’est
exécuté pendant son installation.

Les entrées `xonedo` et `xpad-noone` sont retirées. Le module `xpad` fourni par
le noyau prend en charge les autres manettes ; `xone_wired` doit être chargé
avant lui avec `softdep xpad pre: xone_wired`. Seul `mt76x2u` reste en blacklist.
Cette politique et le firmware Xbox sont configurés côté GLF-OS. Mettre à jour
le paquet seul ne corrige pas les anciens modules NixOS, qui bloquent encore
`xpad` et activent `hardware.xpad-noone`.

Le catalogue et le noyau signé doivent être publiés avant de déployer le
consommateur GLF-OS migré. Les anciennes archives gardent leurs propres sources
et certificats ; elles ne gagnent pas le nouveau pilote rétroactivement.
`xpadneo`, utilisé pour les manettes Bluetooth, reste dans le catalogue.

## OpenRazer

L’entrée réutilise `kernelPackages.openrazer` du noyau sélectionné. Elle étend
l’arbre des modules et la collecte des certificats sans activer le matériel.
Le daemon, les règles udev et les droits utilisateurs restent à configurer côté
consommateur. Le paquet peut être fourni à `hardware.openrazer.packages.kernel`.
