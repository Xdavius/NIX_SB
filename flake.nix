{
  description = "Index des publications NIX_SB vérifiées";
  inputs = {
    nix-sb-source = {
      url = "git+https://github.com/Xdavius/NIX_SB.git?ref=main&rev=777101cb823145a4a70d4d04eb63ff142a654bd9";
      flake = false;
    };
    nix-sb-default-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/release-default.json";
      flake = false;
    };
    nix-sb-default-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/build-default.json";
      flake = false;
    };
    nix-sb-latest-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/release-latest.json";
      flake = false;
    };
    nix-sb-latest-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/build-latest.json";
      flake = false;
    };
    nix-sb-testing-default-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/release-testing-default.json";
      flake = false;
    };
    nix-sb-testing-default-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/build-testing-default.json";
      flake = false;
    };
    nix-sb-testing-latest-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/release-testing-latest.json";
      flake = false;
    };
    nix-sb-testing-latest-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-777101cb823145a4a70d4d04eb63ff142a654bd9-39fadcb3caabc7b815a8cb6eb7285ab7c0a63a69dd39ca7182caa136ee2b9cba/build-testing-latest.json";
      flake = false;
    };
  };
  outputs = _: {};
}
