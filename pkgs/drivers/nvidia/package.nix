# Chaque variante definit un pin ou un attribut de nvidiaPackages dans le JSON.
{ nvidiaPackages, channelProfile ? "current", kernelVariant ? "default" }:
let
  profiles = builtins.fromJSON (builtins.readFile ./version.json);
  variants = profiles.${channelProfile} or (throw "NVIDIA: channelProfile inconnu: ${channelProfile}");
  selected = if builtins.hasAttr kernelVariant variants then variants.${kernelVariant}
    else throw "NVIDIA: variante noyau inconnue: ${kernelVariant}";
in
if selected ? package then
  nvidiaPackages.${selected.package}
else
  nvidiaPackages.mkDriver selected
