#!/bin/bash
# Mission data for "The Solar System" world - about 7 GB from NASA/USGS, JAXA (Kaguya), ESA (Gaia),
# STScI (Hubble OPAL), NASA SDO, ESA/NASA SOHO, PDS and JPL.
# Safe to run again: finished files are skipped, broken ones are resumed.
cd "$(dirname "$0")" || exit 1
export UA="Mozilla/5.0 (Macintosh; solar-system-world data fetch)"
S3=https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic
EO=https://assets.science.nasa.gov/content/dam/science/esd/eo/images
OPAL=https://archive.stsci.edu/hlsps/opal
GEO=https://pds-geosciences.wustl.edu
RSS=https://pds-rings.seti.org/holdings/volumes/CORSS_8xxx/CORSS_8001/data/Rev007/Rev007E/Rev007E_RSS_2005_123_X43_E
WMS='https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&CRS=EPSG:4326&BBOX=-90,-180,90,180&FORMAT=image/jpeg&STYLES=&WIDTH=8192&HEIGHT=4096&TIME=2026-11-26&LAYERS='
SB='https://ssd-api.jpl.nasa.gov/sbdb_query.api?full-prec=1'
AF='fields=spkid,pdes,name,a,e,i,om,w,ma,epoch,H,diameter,albedo,rot_per,class,condition_code'
cat > files.txt <<EOF
get sun_sdo_hmi_flat_4096.jpg https://sdo.gsfc.nasa.gov/assets/img/latest/latest_4096_HMIIF.jpg
get opal_readme.txt $OPAL/hlsp_opal_hst_wfc3-uvis_jupiter-saturn-uranus-neptune_all_v1_readme.txt
get opal_jupiter_2025a.tif $OPAL/cycle32/jupiter/hlsp_opal_hst_wfc3-uvis_jupiter-2025a_f395n-f502n-f631n_v1_globalmap.tif
get opal_saturn_2026a.tif $OPAL/cycle33/saturn/hlsp_opal_hst_wfc3-uvis_saturn-2026a_f395n-f502n-f631n_v1_globalmap.tif
get opal_uranus_2026a.tif $OPAL/cycle34/uranus/hlsp_opal_hst_wfc3-uvis_uranus-2026a_f657n-f547m-f467m_v1_globalmap.tif
get opal_neptune_2026a.tif $OPAL/cycle33/neptune/hlsp_opal_hst_wfc3-uvis_neptune-2026a_f467m-f547m-f657n_v1_globalmap.tif
get earth_viirs_noaa20_20261126.jpg ${WMS}VIIRS_NOAA20_CorrectedReflectance_TrueColor
get earth_viirs_snpp_20261126.jpg ${WMS}VIIRS_SNPP_CorrectedReflectance_TrueColor
get earth_bmng_200411_21600.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x10800.jpg
get earth_blackmarble_2016_3km.jpg $EO/imagerecords/144000/144898/BlackMarble_2016_3km.jpg
get earth_gebco_elev_21600.jpg $EO/bmng/topography/gebco_08_rev_elev_21600x10800.jpg
get earth_gebco_bath_21600.jpg $EO/bmng/bathymetry/gebco_08_rev_bath_21600x10800.jpg
get rings_rss_rev007_x43_tau01km.lbl $RSS/RSS_2005_123_X43_E_TAU_01KM.LBL
get rings_rss_rev007_x43_tau01km.tab $RSS/RSS_2005_123_X43_E_TAU_01KM.TAB
get titan_iss_4km.tif $S3/Titan_ISS_P19658_Mosaic_Global_4km.tif
get iapetus_783m.tif $S3/Iapetus_Cassini_Voyager_mosaic_global_783m.tif
get ceres_dawn_20ppd.tif $S3/Ceres_Dawn_FC_DLR_global_20ppd_Oct2015.tif
get phobos_hrsc_dem_2ppd.tif $S3/Phobos_ME_HRSC_DEM_Global_2ppd.tif
get moon_lola_albedo_10ppd.tif $S3/Lunar_LRO_LOLA_Albedo_Global_10ppd.tif
get moon_lola_ldem_16.lbl $GEO/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/lola_gdr/cylindrical/img/ldem_16.lbl
get moon_lola_ldem_16.img $GEO/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/lola_gdr/cylindrical/img/ldem_16.img
get moon_lola_ldem_64.lbl $GEO/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/lola_gdr/cylindrical/img/ldem_64.lbl
get mars_mola_megt_32ppd.lbl $GEO/mgs/mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg032/megt90n000fb.lbl
get venus_magellan_c3mdir_color_4641m.tif $S3/Venus_Magellan_C3-MDIR_Colorized_Global_Mosaic_4641m.tif
get venus_magellan_topo_4641m.tif $S3/Venus_Magellan_Topography_Global_4641m_v02.tif
get sbdb_comets.json $SB&sb-kind=c&fields=spkid,full_name,q,e,i,om,w,tp,epoch,M1,K1,class,prefix
get sbdb_numbered_0.json $SB&sb-kind=a&sb-ns=n&$AF&limit=200000&limit-from=0
get sbdb_numbered_1.json $SB&sb-kind=a&sb-ns=n&$AF&limit=200000&limit-from=200000
get sbdb_numbered_2.json $SB&sb-kind=a&sb-ns=n&$AF&limit=200000&limit-from=400000
get sbdb_numbered_3.json $SB&sb-kind=a&sb-ns=n&$AF&limit=200000&limit-from=600000
get sbdb_numbered_4.json $SB&sb-kind=a&sb-ns=n&$AF&limit=200000&limit-from=800000
get sbdb_unnumbered_0.json $SB&sb-kind=a&sb-ns=u&$AF&limit=200000&limit-from=0
get sbdb_unnumbered_1.json $SB&sb-kind=a&sb-ns=u&$AF&limit=200000&limit-from=200000
get sbdb_unnumbered_2.json $SB&sb-kind=a&sb-ns=u&$AF&limit=200000&limit-from=400000
get sbdb_unnumbered_3.json $SB&sb-kind=a&sb-ns=u&$AF&limit=200000&limit-from=600000
big mars_mola_megt_32ppd.img $GEO/mgs/mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg032/megt90n000fb.img
big mars_viking_color_925m.tif $S3/Mars_Viking_ClrMosaic_global_925m.tif
big mercury_messenger_md3color_64ppd.tif $S3/Mercury_MESSENGER_MDIS_Basemap_MD3Color_Mosaic_Global_64ppd.tif
big moon_kaguya_tc_ortho_64ppd.tif $S3/Lunar_Kaguya_TC_Ortho_Global_64ppd_v02.tif
big moon_lola_ldem_64.img $GEO/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/lola_gdr/cylindrical/img/ldem_64.img
big mercury_messenger_dem_665m.tif $S3/Mercury_Messenger_USGS_DEM_Global_665m_v2.tif
big io_color_1km.tif $S3/Io_GalileoSSI-Voyager_Global_Mosaic_ClrMerge_1km.tif
big europa_500m.tif $S3/Europa_Voyager_GalileoSSI_global_mosaic_500m.tif
big ganymede_color_1435m.tif $S3/Ganymede_Voyager_GalileoSSI_Global_ClrMosaic_1435m.tif
big callisto_1km.tif $S3/Callisto_Voyager_GalileoSSI_global_mosaic_1km.tif
big enceladus_110m.tif $S3/Enceladus_Cassini_mosaic_global_110m.tif
big tethys_293m.tif $S3/Tethys_Cassini_mosaic_global_293m.tif
big dione_154m.tif $S3/Dione_Cassini_Voyager_mosaic_global_154m.tif
big rhea_417m.tif $S3/Rhea_Cassini_Voyager_mosaic_global_417m.tif
big triton_color_600m.tif $S3/Triton_Voyager2_ClrMosaic_GlobalFill_600m.tif
big pluto_300m.tif $S3/Pluto_NewHorizons_Global_Mosaic_300m_Jul2017_8bit.tif
big charon_300m.tif $S3/Charon_NewHorizons_Global_Mosaic_300m_Jul2017_8bit.tif
big vesta_dawn_74ppd.tif $S3/Vesta_Dawn_FC_HAMO_Mosaic_Global_74ppd.tif
big phobos_viking_40ppd.tif $S3/Phobos_Viking_Mosaic_40ppd_DLRcontrol.tif
big gaia_edr3_sky_16k.png https://sci.esa.int/documents/33580/35361/Gaia_EDR3_flux_cartesian_16k.png/f116e989-fc70-0dac-e453-f1f2141420be?version=1.0&t=1606986368242&download=true
big earth_bmng_200411_A1.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.A1.jpg
big earth_bmng_200411_B1.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.B1.jpg
big earth_bmng_200411_C1.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.C1.jpg
big earth_bmng_200411_D1.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.D1.jpg
big earth_bmng_200411_A2.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.A2.jpg
big earth_bmng_200411_B2.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.B2.jpg
big earth_bmng_200411_C2.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.C2.jpg
big earth_bmng_200411_D2.jpg $EO/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x21600x21600.D2.jpg
EOF

# one file in one stream, resumable
get() {
  local name="$1" url="$2" code rc resume="-C -" try
  [ -s "$name" ] && { echo "have   $name"; return 0; }
  case "$url" in *ssd-api*|*wms.cgi*|*latest*) resume="";; esac
  for try in 1 2 3 4 5 6 7 8; do
    [ -z "$resume" ] && rm -f "$name.part"
    code=$(curl -L --fail -sS -A "$UA" --connect-timeout 30 --speed-limit 500 --speed-time 120 $resume -o "$name.part" -w "%{http_code}" "$url"); rc=$?
    if [ $rc -eq 0 ] || [ "$code" = "416" ]; then mv "$name.part" "$name"; printf "done   %-40s %6s\n" "$name" "$(du -h "$name" | cut -f1)"; return 0; fi
    echo "retry  $name (try $try, http $code)"; sleep $((try * 5))
  done
  echo "FAILED $name - run the script again to resume"; return 1
}
# one big file in 6 parallel byte ranges, each resumable
big() {
  local name="$1" url="$2" size n=6 chunk i s e want have ok=1
  [ -s "$name" ] && { echo "have   $name"; return 0; }
  size=$(curl -sIL -A "$UA" --connect-timeout 30 "$url" | tr -d '\r' | awk 'tolower($1)=="content-length:"{v=$2} END{print v+0}')
  if [ "$size" -lt 50000000 ]; then get "$name" "$url"; return $?; fi
  chunk=$(( (size + n - 1) / n ))
  for i in 0 1 2 3 4 5; do
    s=$(( i * chunk )); e=$(( s + chunk - 1 )); [ $e -ge $size ] && e=$(( size - 1 )); want=$(( e - s + 1 ))
    ( for try in 1 2 3 4 5 6 7 8; do
        have=$(stat -f%z "$name.p$i" 2>/dev/null || echo 0)
        [ "$have" -eq "$want" ] && exit 0
        [ "$have" -gt "$want" ] && { rm -f "$name.p$i"; have=0; }
        curl -L --fail -sS -A "$UA" --connect-timeout 30 --speed-limit 500 --speed-time 120 -r "$(( s + have ))-$e" "$url" >> "$name.p$i"
        have=$(stat -f%z "$name.p$i" 2>/dev/null || echo 0); [ "$have" -eq "$want" ] && exit 0
        sleep $(( try * 5 ))
      done; exit 1 ) &
  done
  wait
  for i in 0 1 2 3 4 5; do
    s=$(( i * chunk )); e=$(( s + chunk - 1 )); [ $e -ge $size ] && e=$(( size - 1 ))
    [ "$(stat -f%z "$name.p$i" 2>/dev/null || echo 0)" -eq $(( e - s + 1 )) ] || ok=0
  done
  if [ $ok = 1 ]; then cat "$name.p0" "$name.p1" "$name.p2" "$name.p3" "$name.p4" "$name.p5" > "$name" && rm -f "$name".p?
    printf "done   %-40s %6s\n" "$name" "$(du -h "$name" | cut -f1)"
  else echo "FAILED $name - run the script again to resume"; return 1; fi
}
opt() { get "$@" || true; }
export -f get big opt

# The Sun as SDO saw it: the newest 4096-px images of today (UTC) in every channel, and one 2048-px image a day
# for the last 27 days (one solar rotation) so the far side can be assembled the way synoptic maps are made.
SDOB=https://sdo.gsfc.nasa.gov/assets/img/browse
mkdir -p sun
day_of() { date -u -v-"$1"d +%Y/%m/%d 2>/dev/null || date -u -d "-$1 day" +%Y/%m/%d; }
echo "Listing the SDO image archive for the last 27 days..."
for d in $(seq 0 27); do
  day=$(day_of "$d")
  list=$(curl -s -A "$UA" --connect-timeout 30 --max-time 120 "$SDOB/$day/")
  if [ "$d" = 0 ]; then chans="HMIIF HMIB HMID 0171 0193 0211 0304 0131 0335 0094 1600 1700"; pick="tail -1"; res=4096
  else chans="HMIIF HMIB 0171 0193 0211 0304 1700"; pick="head -1"; res=2048; fi
  for ch in $chans; do
    f=$(printf "%s" "$list" | grep -o "[0-9]\{8\}_[0-9]\{6\}_${res}_${ch}\.jpg" | sort -u | $pick)
    [ -n "$f" ] && echo "opt sun/$f $SDOB/$day/$f" >> files.txt
  done
done
# SOHO LASCO coronagraphs (outer corona, 2-30 solar radii), newest images
echo "opt sun/lasco_c2_latest.jpg https://soho.nascom.nasa.gov/data/realtime/c2/1024/latest.jpg" >> files.txt
echo "opt sun/lasco_c3_latest.jpg https://soho.nascom.nasa.gov/data/realtime/c3/1024/latest.jpg" >> files.txt

total=$(grep -c . files.txt)
echo "Fetching $total files (about 7 GB) into $(pwd)"
echo "You can leave this running; if it stops, run the same command again and it picks up where it left off."
( while sleep 60; do echo "   ... $(du -sh . | cut -f1) so far ($(date +%H:%M))"; done ) & ticker=$!
xargs -P 4 -n 3 bash -c '"$0" "$1" "$2"' < files.txt
kill $ticker 2>/dev/null
miss=0; while read -r mode name url; do [ "$mode" = opt ] && continue; [ -s "$name" ] || { echo "missing: $name"; miss=$((miss + 1)); }; done < files.txt
if [ $miss -eq 0 ]; then date > ALL_DONE.txt; echo; echo "ALL DONE - $(du -sh . | cut -f1) in $(pwd)"; else echo; echo "$miss files missing - run the command again to finish them."; fi
