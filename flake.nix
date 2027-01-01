{
  description = "Index des publications NIX_SB vérifiées";
  inputs = {
    nix-sb-source = {
      url = "git+https://github.com/Xdavius/NIX_SB.git?ref=main&rev=87373f15d42576d5a04a78cbde22105355f047c4";
      flake = false;
    };
    nix-sb-default-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/release-default.json";
      flake = false;
    };
    nix-sb-default-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/build-default.json";
      flake = false;
    };
    nix-sb-latest-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/release-latest.json";
      flake = false;
    };
    nix-sb-latest-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/build-latest.json";
      flake = false;
    };
    nix-sb-testing-default-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/release-testing-default.json";
      flake = false;
    };
    nix-sb-testing-default-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/build-testing-default.json";
      flake = false;
    };
    nix-sb-testing-latest-release = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/release-testing-latest.json";
      flake = false;
    };
    nix-sb-testing-latest-build = {
      type = "file";
      url = "https://github.com/Xdavius/NIX_SB/releases/download/secureboot-bundle-0d6e4079e367-87373f15d42576d5a04a78cbde22105355f047c4-2b6b702cfdc6c25403ee8754cb24a2d7c5db53bda557fc8898f78e0f338c8c33/build-testing-latest.json";
      flake = false;
    };
  };
  outputs = _: {};
}
