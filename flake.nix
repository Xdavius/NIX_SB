{
  description = "Index des publications NIX_SB vérifiées";
  inputs = {
    nix-sb-source = {
      url = "git+https://github.com/Xdavius/NIX_SB.git?ref=main&rev=777101cb823145a4a70d4d04eb63ff142a654bd9";
      flake = false;
    };
    nix-sb-default-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/release-default.json";
      flake = false;
    };
    nix-sb-default-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/build-default.json";
      flake = false;
    };
    nix-sb-latest-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/release-latest.json";
      flake = false;
    };
    nix-sb-latest-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/build-latest.json";
      flake = false;
    };
    nix-sb-testing-default-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/release-testing-default.json";
      flake = false;
    };
    nix-sb-testing-default-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/build-testing-default.json";
      flake = false;
    };
    nix-sb-testing-latest-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/release-testing-latest.json";
      flake = false;
    };
    nix-sb-testing-latest-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-862f8d84a324870092b5987c3b3d72119be9c2afcc4facb1f0e2acbd07993a2f/build-testing-latest.json";
      flake = false;
    };
  };
  outputs = _: {};
}
