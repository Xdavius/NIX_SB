{
  description = "NIX_SB : paquets noyau de confiance, drivers et outils Secure Boot";
  inputs = {
    # Rising utilise le meme channel que GLF-OS ; le lock fixe son commit.
    glf-channels.url = "git+https://framagit.org/gaming-linux-fr/glf-os/channels-glfos/glf-os-channels.git?ref=main";
    testing-channels.url = "git+https://framagit.org/gaming-linux-fr/glf-os/channels-glfos/testing-channels.git?ref=main";
    testing-nixpkgs.follows = "testing-channels/nixpkgs";
    testing-nixpkgs-unstable.follows = "testing-channels/nixpkgs-unstable";
    nixpkgs.follows = "glf-channels/nixpkgs";
    nixpkgs-unstable.follows = "glf-channels/nixpkgs-unstable";
  };


  outputs = { self, nixpkgs, testing-nixpkgs, ... }:
    let
      forChannel = nixpkgs: kernelVariant:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
        config.allowUnfreePredicate = package:
          nixpkgs.lib.hasPrefix "nvidia" (nixpkgs.lib.getName package);
      };
      sb = pkgs.callPackage ./default.nix { inherit kernelVariant; };
      target = nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { inherit sb; };
        modules = [ ./tests/fixtures/machine.nix ];
      };
      variantModules = excluded: pkgs.callPackage ./pkgs/modules-tree {
        inherit (sb) kernelPackages;
        approvedModules = builtins.removeAttrs sb.drivers [ excluded ];
      };
      testEnvironment = {
        GLF_TEST_NIXPKGS = nixpkgs.outPath;
        GLF_TEST_BOOT = "${pkgs.systemd}/lib/systemd/boot/efi/systemd-bootx64.efi";
        GLF_TEST_STUB = "${pkgs.systemd}/lib/systemd/boot/efi/linuxx64.efi.stub";
        GLF_TEST_UKIFY = "${pkgs.systemdUkify}/lib/systemd/ukify";
        GLF_TEST_SHIM = "${sb.rocky-shim}/share/efi";
      };
    in {
      legacyPackages.${system} = sb;
      packages.${system} = {
        inherit (sb) kernel certificates boot-tools rocky-shim secureboot-certificate nvidia refind multiboot-assets;
        base-kernel = sb.kernelPackages.kernel;
        modules-tree = sb.modulesTree;
        default = sb.kernel;
        uki = target.config.system.build.uki;
        systemd-boot = pkgs.runCommand "glf-systemd-boot-unsigned" {} ''
          mkdir -p "$out"
          cp ${pkgs.systemd}/lib/systemd/boot/efi/systemd-bootx64.efi "$out/"
        '';
        enrollment = pkgs.callPackage ./tests/fixtures/enrollment.nix { rockyShim = sb.rocky-shim; };
      } // sb.drivers;
      nixosConfigurations.prototype = target;
      checks.${system} = {
        packages = import ./tests/packages.nix { inherit pkgs sb target kernelVariant; };
        multiboot-module = import ./tests/multiboot-module.nix { inherit pkgs sb; };
      };
      devShells.${system} = {
        ci = pkgs.mkShell (testEnvironment // {
          packages = with pkgs; [ bash coreutils gh openssl sbsigntool jq shellcheck python3 actionlint binutils ];
        });
        vm = pkgs.mkShell (testEnvironment // {
          packages = with pkgs; [ python3 qemu_test python3Packages.virt-firmware
            openssl sbsigntool cpio gzip zstd dosfstools mtools coreutils kmod ];
          GLF_VM_MODULES = "${sb.modulesTree}";
          GLF_VM_MODULES_XONE = "${variantModules "xonedo"}";
          GLF_VM_MODULES_XONEDO = "${variantModules "xone"}";
          GLF_VM_FIRMWARE = "${pkgs.OVMFFull.fd}/FV";
          GLF_VM_BUSYBOX = "${pkgs.pkgsStatic.busybox}/bin/busybox";
        });
      };
    };
      currentDefault = forChannel nixpkgs "default";
      currentLatest = forChannel nixpkgs "latest";
      testingDefault = forChannel testing-nixpkgs "default";
      testingLatest = forChannel testing-nixpkgs "latest";
      testingUpstream = forChannel testing-nixpkgs "upstream-latest";
      upstreamAttrs = attrs: builtins.listToAttrs (map (name: {
        name = "upstream-latest-${name}"; value = attrs.${name};
      }) (builtins.attrNames attrs));
      latestAttrs = attrs: builtins.listToAttrs (map (name: {
        name = "latest-${name}"; value = attrs.${name};
      }) (builtins.attrNames attrs));
      current = currentDefault // {
        packages.${system} = currentDefault.packages.${system} // latestAttrs currentLatest.packages.${system};
        checks.${system} = currentDefault.checks.${system} // latestAttrs currentLatest.checks.${system};
        devShells.${system} = currentDefault.devShells.${system} // latestAttrs currentLatest.devShells.${system};
        legacyPackages.${system} = currentDefault.legacyPackages.${system} // {
          latest = currentLatest.legacyPackages.${system};
        };
      };
      testing = testingDefault // {
        packages.${system} = testingDefault.packages.${system} // latestAttrs testingLatest.packages.${system} // upstreamAttrs testingUpstream.packages.${system};
        checks.${system} = testingDefault.checks.${system} // latestAttrs testingLatest.checks.${system} // upstreamAttrs testingUpstream.checks.${system};
        devShells.${system} = testingDefault.devShells.${system} // latestAttrs testingLatest.devShells.${system} // upstreamAttrs testingUpstream.devShells.${system};
        legacyPackages.${system} = testingDefault.legacyPackages.${system} // {
          latest = testingLatest.legacyPackages.${system};
          upstream-latest = testingUpstream.legacyPackages.${system};
        };
      };
      system = "x86_64-linux";
      prefix = attrs: builtins.listToAttrs (map (name: {
        name = "testing-${name}"; value = attrs.${name};
      }) (builtins.attrNames attrs));
    in current // {
      packages.${system} = current.packages.${system} // prefix testing.packages.${system};
      checks.${system} = current.checks.${system} // prefix testing.checks.${system};
      devShells.${system} = current.devShells.${system} // prefix testing.devShells.${system};
      legacyPackages.${system} = current.legacyPackages.${system} // { testing = testing.legacyPackages.${system}; };
      nixosConfigurations = current.nixosConfigurations // { testing-prototype = testing.nixosConfigurations.prototype; };
    };
}
