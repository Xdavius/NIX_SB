{ pkgs, channelProfile ? "current", kernelVariant ? "default" }:
let
  profiles = builtins.fromJSON (builtins.readFile ./kernel.json);
  variants = profiles.${channelProfile} or (throw "channelProfile: canal inconnu: ${channelProfile}");
  valid = builtins.isAttrs variants
    && builtins.attrNames variants == [ "default" "latest" ]
    && builtins.isString variants.default
    && builtins.isString variants.latest;
  name = variants.${kernelVariant} or (throw "kernelVariant: variante inconnue: ${kernelVariant}");
in
if !valid then
  throw "pkgs/kernel/kernel.json: attendu default et latest de type chaine pour ${channelProfile}"
else if !(builtins.hasAttr name pkgs) then
  throw "pkgs/kernel/kernel.json: attribut nixpkgs inconnu: ${name}"
else
  let selected = pkgs.${name};
  in if selected ? kernel && selected ? rebuildImage then selected
  else throw "pkgs/kernel/kernel.json: ${name} doit etre un ensemble kernelPackages avec rebuildImage"
