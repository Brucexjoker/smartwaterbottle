# Fusion 360 model: smart water bottle v3

`bottle_fusion_v3/bottle_fusion_v3.py` builds Base, Body, Cap and Lid in assembled position (Z up, mm).

## Run (Windows)
1. Fusion 360 > Utilities > Add-Ins (Shift+S) > Scripts tab.
2. Green "+" > "Script or add-in from device" > select the `bottle_fusion_v3` folder.
3. Select `bottle_fusion_v3` > Run. A new design opens; a message box shows the result.
4. Output: `bottle_fusion_v3/last_run.log` and `bottle_fusion_v3/out/` (STL per part, `.f3d`).
   Create an empty `quiet.flag` file next to the script to suppress the message box.

## Status
UNTESTED in Fusion. Written from the v3 description because `cad/bottle_v3.py` was not available on this PC.
Dimensions I assumed: 22 mm necks at both body ends (cap and base slide over them), 4.5 mm body wall
(so the 3 mm wire channel does not breach the water), 2 mm sleeve notches, 4 mm spout boss, A3144 skin 1 mm.
Total height to the cap plate is 250 mm; the spout and lid add about 7 mm above that.

## Sensor recess switch
`TOF_FACE = "inside"` cuts the recess from the cap underside (skin on top, the sensor would look up).
`TOF_FACE = "top"` cuts a pocket from the outside, skin faces the water (sensor looks down). Decision still open.

---

# Fusion 360 model: smart water bottle v4

`bottle_fusion_v4/` is the V4 mechanical design: stationary tilted ToF sensor in a fixed upper collar, passive lid,
sealed chamber with a dry wiring channel, removable electronics base on a rotating collar. It was run and checked
in Fusion (unlike v3). Start with `bottle_fusion_v4/README.md`. v3 above is kept unchanged for reference.
