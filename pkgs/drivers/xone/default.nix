{ stdenv, lib, fetchFromGitHub, kernel, kernelModuleMakeFlags }:
stdenv.mkDerivation (finalAttrs: {
  pname = "xone";
  version = "0.6.2";
  src = fetchFromGitHub {
    owner = "dlundqvist";
    repo = "xone";
    tag = "v${finalAttrs.version}";
    hash = "sha256-rBGXDXx3PkuN+qSsl/oWJrqsdaUtoxowxe4OB6w3hFw=";
  };
  setSourceRoot = ''
    export sourceRoot=$(pwd)/${finalAttrs.src.name}
  '';
  nativeBuildInputs = kernel.moduleBuildDependencies;
  makeFlags = kernelModuleMakeFlags ++ [
    "-C" "${kernel.dev}/lib/modules/${kernel.modDirVersion}/build"
    "M=$(sourceRoot)"
    "VERSION=${finalAttrs.version}"
    "DEPMOD=true"
  ];
  enableParallelBuilding = true;
  buildFlags = [ "modules" ];
  # Kbuild preserves module signatures and .ko.cer certificates. No DKMS,
  # modprobe changes or firmware downloads during the package installation.
  installFlags = [
    "INSTALL_MOD_PATH=${placeholder "out"}"
    "INSTALL_MOD_DIR=extra/xone"
  ];
  installTargets = [ "modules_install" ];
  meta = {
    description = "Pilote Xbox One et Xbox Series, filaire et dongle, compatible avec xpad";
    homepage = "https://github.com/dlundqvist/xone";
    changelog = "https://github.com/dlundqvist/xone/releases/tag/v${finalAttrs.version}";
    license = lib.licenses.gpl2Plus;
    platforms = lib.platforms.linux;
    # Older kernels need extra compatibility patches; GLF uses 7.3 and newer.
    broken = kernel.kernelOlder "6.8";
  };
})
