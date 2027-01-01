# Utiliser le noyau et les drivers

## Choisir le noyau dans NIX_SB

`pkgs/kernel/kernel.json` définit deux variantes par canal. Le profil stable
`current` utilise Linux 7.3 pour `default` et `latest`.
Le profil `testing` utilise Linux 7.3 pour `default` et suit
`linuxPackages_latest` pour `latest`. Le patchlevel exact dépend du nixpkgs
fourni par le channel GLF-OS. Le noyau choisi doit prendre en charge kmodigest
et rebuildImage.

## Consommer l’ensemble

```nix
let
  # pkgs provient des channels GLF-OS ; la CI doit utiliser le meme socle.
  sb = pkgs.callPackage sourceNixSb { signedReleaseFile = ./release.json; };
in {
  boot.kernelPackages = sb.kernelPackages;
  boot.extraModulePackages = [ sb.drivers.hid-fanatecff ];
}
```

Exemple documentaire uniquement, sans modification GLF-OS. La configuration
complète doit ajouter les paramètres de vérification et l’installation depuis
la publication signée décrits dans integration-glfos.md à la racine. L’initrd et le matériel restent propres au poste.

Pour GLF-OS, la sous-flake `glf-apps/glf-kernel-center` suit l’index sur `publish`.
Il référence ensemble la source `flake = false` au SHA publié et ses métadonnées.
Le résolveur de GLF-OS actualise automatiquement le lock et les pins des channels ;
l’overlay appelle `default.nix` avec `callPackage`. Aucun descripteur manuel
n’est nécessaire dans le parcours `glf-update`.
Les modules utilisent `pkgs.glf-kernel-center` ; ils n’importent pas la flake NIX_SB.
`channels-glfos` reste responsable de nixpkgs et nixpkgs-unstable par version.
L’import ne télécharge pas un autre nixpkgs et ne lit pas le lock NIX_SB.
Avec un descripteur signé, son champ `profile` détermine le canal par défaut.
Pour choisir explicitement un canal, passer `channelProfile = "current"` ou
`channelProfile = "testing"`. Sans descripteur, l’import choisit `current` par défaut.
Voir [l’intégration glf-apps](../integration-glfos.md).

`sb.kernelPackages.kernel` est le noyau de base pour l’initrd et les modules.
`sb.kernel` est uniquement son image enrichie, à comparer au noyau signé de la publication.
`sb.certificates` contient modules.cer, bundle.sha256 et approved-modules.json.
Les définitions individuelles restent importables avec callPackage ; pour un
driver, utiliser `sb.kernelPackages.callPackage` afin de garder le même noyau.

`sb.boot-tools` fournit glf-secureboot-install, sans réseau ni signature locale.
Les assets du menu sont disponibles dans `sb.boot-tools-multiboot` (équivalent à
`sb.boot-tools.override { withMultiboot = true; }`). Le module NixOS choisit cette
variante automatiquement si `glf.multiboot.enable` est activé.
Avec signedReleaseFile, sb.signed expose bundle, kernel et bootloader.
Voir [le guide complet](../integration-glfos.md) pour les métadonnées v2.
La flake propose aussi base-kernel, kernel, certificates, modules-tree et les
paquets de drivers. Les sorties uki et enrollment restent des artefacts de test.

## NVIDIA

NIX_SB expose `sb.nvidia` (paquet complet) et `sb.drivers.nvidia-open` (modules).
Les entrées du stable et `testing/default` épinglent NVIDIA 620.85.02 avec
les cinq hashes dans `pkgs/drivers/nvidia/version.json`. `testing/latest`
utilise `kernelPackages.nvidiaPackages.latest` du nixpkgs testing.
Le consommateur utilise `hardware.nvidia.package = sb.nvidia;` et
`hardware.nvidia.open = true;` lorsque NVIDIA est activé. Il conserve la gestion
matérielle de PRIME, des services et de l’énergie. Cet exemple ne modifie pas GLF-OS.
Le nixpkgs fourni à callPackage doit autoriser les composants NVIDIA non libres.
