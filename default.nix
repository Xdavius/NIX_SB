{ pkgs, catalogueFile ? ./pkgs/drivers/catalogue.json, signedReleaseFile ? null, kernelVariant ? "default"
, channelProfile ? (if signedReleaseFile == null then "current"
    else (builtins.fromJSON (builtins.readFile signedReleaseFile)).profile) }:
let
  inherit (pkgs) callPackage;
  kernelPackages = import ./pkgs/kernel/select.nix { inherit pkgs channelProfile kernelVariant; };
  drivers = builtins.removeAttrs (callPackage ./pkgs/drivers {
    inherit kernelPackages catalogueFile channelProfile kernelVariant;
  }) [ "override" "overrideDerivation" ];
  modulesTree = callPackage ./pkgs/modules-tree {
    inherit kernelPackages;
    approvedModules = drivers;
  };
  shared = { inherit kernelPackages modulesTree; approvedModules = drivers; };
in rec {
  inherit kernelPackages drivers modulesTree;
  nvidia = kernelPackages.callPackage ./pkgs/drivers/nvidia/package.nix { inherit channelProfile kernelVariant; };
  kernel = callPackage ./pkgs/kernel shared;
  certificates = callPackage ./pkgs/certificates shared;
  refind = callPackage ./pkgs/refind {};
  multiboot-assets = callPackage ./pkgs/multiboot-assets { inherit refind; };
  boot-tools = callPackage ./pkgs/boot-tools { multibootAssets = multiboot-assets; };
  boot-tools-multiboot = boot-tools.override { withMultiboot = true; };
  nixosModule = ./modules/multiboot.nix;
  secureboot-certificate = callPackage ./pkgs/secureboot-certificate {};
  signed = if signedReleaseFile == null then null else callPackage ./pkgs/signed {
    inherit kernel refind channelProfile kernelVariant;
    rockyShim = rocky-shim;
    releaseFile = signedReleaseFile;
  };
  rocky-shim = callPackage ./pkgs/rocky-shim {};
}
