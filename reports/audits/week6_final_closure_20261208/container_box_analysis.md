# Container Box, Fragment, TRUN & Byte-Offset Forensic Analysis

- Dataset Directory: `D:\DACN_NCKH\datasets\negative_videos`

- Mode: Strictly Read-Only (`SHA-256` verified before and after)


## VN_NEG_10.mp4
- File Size: `291944941` bytes (`278.42 MiB`)
- SHA-256: `3ED5B015393CE74D1DA992DECE66CE4A4B7ABCD4B77CE5D3D23264794C4EACBE` (Matches metadata CSV: `True`)
- Container format duration (`ffprobe`): `497.225578` s
- Video stream: codec=`h264` `1920x1080`, `r_frame_rate=60000/1001`, `avg_frame_rate=60000/1001`, `nb_frames=None`, `duration=443.075967` s
- Audio stream: codec=`aac`, `sample_rate=44100`, `nb_frames=None`, `duration=497.225578` s
- FFprobe Video packets: `26558`, Audio packets: `21413`
- Decoded Video frames (`ffprobe -show_frames`): `26557` (`first_pts=0.016683`, `last_pts=443.059283`)
- Top-level boxes count: `165` (`moof`=81, `mdat`=81, `mfra`=1)

### Top-level Box Table (head/tail + anomalous boxes)
| # | Type | Offset | End | Size | RawSize32 | Size==0 | Truncated |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | `ftyp` | `0` | `36` | `36` | `36` | `False` | `False` |
| 1 | `moov` | `36` | `1503` | `1467` | `1467` | `False` | `False` |
| 2 | `moof` | `1503` | `6235` | `4732` | `4732` | `False` | `False` |
| 3 | `mdat` | `6235` | `4049363` | `4043128` | `4043128` | `False` | `False` |
| 4 | `moof` | `4049363` | `4053147` | `3784` | `3784` | `False` | `False` |
| 5 | `mdat` | `4053147` | `7346143` | `3292996` | `3292996` | `False` | `False` |
| 159 | `mdat` | `282535317` | `285788222` | `3252905` | `3252905` | `False` | `False` |
| 160 | `moof` | `285788222` | `285792006` | `3784` | `3784` | `False` | `False` |
| 161 | `mdat` | `285792006` | `289348613` | `3556607` | `3556607` | `False` | `False` |
| 162 | `moof` | `289348613` | `289359853` | `11240` | `11240` | `False` | `False` |
| 163 | `mdat` | `289359853` | `291941791` | `2581938` | `2581938` | `False` | `False` |
| 164 | `mfra` | `291941791` | `291944941` | `3150` | `3150` | `False` | `False` |

### Final Fragments (`moof` / `traf` / `tfhd` / `tfdt` / `trun` / `mdat`)
- **moof[79]**: `offset=285788222`, `end=285792006`, `raw_size32=3784`, `size_zero=False`, `mfhd_seq=80`
  - child `mfhd`: `offset=285788230`, `size=16`, `raw_size32=16`, `size_zero=False`
  - child `traf`: `offset=285788246`, `size=2728`, `raw_size32=2728`, `size_zero=False`
  - child `traf`: `offset=285790974`, `size=1032`, `raw_size32=1032`, `size_zero=False`
  - **traf track_id=1**, `offset=285788246`, `size=2728`, `base_dts=26096070`
    - `tfhd`: `offset=285788254`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=285788290`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=285788310`, `size=2664`, `raw_size32=2664`, `size_zero=False`
    - **trun**: `offset=285788310`, `size=2664`, `raw_size32=2664`, `size_zero=False`, `flags=0xa05`, `declared_samples=330`, `parsed_samples=330`, `data_offset_rel=3792`, `data_offset_abs=285792014`, `sample_size_sum=3468653`
  - **traf track_id=2**, `offset=285790974`, `size=1032`, `base_dts=19181280`
    - `tfhd`: `offset=285790982`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=285791018`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=285791038`, `size=968`, `raw_size32=968`, `size_zero=False`
    - **trun**: `offset=285791038`, `size=968`, `raw_size32=968`, `size_zero=False`, `flags=0x201`, `declared_samples=237`, `parsed_samples=237`, `data_offset_rel=3472445`, `data_offset_abs=289260667`, `sample_size_sum=87946`
- **moof[80]**: `offset=289348613`, `end=289359853`, `raw_size32=11240`, `size_zero=False`, `mfhd_seq=81`
  - child `mfhd`: `offset=289348621`, `size=16`, `raw_size32=16`, `size_zero=False`
  - child `traf`: `offset=289348637`, `size=1352`, `raw_size32=1352`, `size_zero=False`
  - child `traf`: `offset=289349989`, `size=9864`, `raw_size32=9864`, `size_zero=False`
  - **traf track_id=1**, `offset=289348637`, `size=1352`, `base_dts=26426400`
    - `tfhd`: `offset=289348645`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=289348681`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=289348701`, `size=1288`, `raw_size32=1288`, `size_zero=False`
    - **trun**: `offset=289348701`, `size=1288`, `raw_size32=1288`, `size_zero=False`, `flags=0xa05`, `declared_samples=158`, `parsed_samples=158`, `data_offset_rel=11248`, `data_offset_abs=289359861`, `sample_size_sum=1673790`
  - **traf track_id=2**, `offset=289349989`, `size=9864`, `base_dts=19423968`
    - `tfhd`: `offset=289349997`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=289350033`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=289350053`, `size=9800`, `raw_size32=9800`, `size_zero=False`
    - **trun**: `offset=289350053`, `size=9800`, `raw_size32=9800`, `size_zero=False`, `flags=0x201`, `declared_samples=2445`, `parsed_samples=2445`, `data_offset_rel=1685038`, `data_offset_abs=291033651`, `sample_size_sum=908140`

### All-Packet AVCC Integrity Sweep (`ffprobe` `26558` video packets)
- Invalid AVCC video packets count: `1`
  - `pkt_idx_0=26557` (`1-based=#26558`), `pos=291026498`, `size=7153`, `pts_time=443.075967`, detail: `nal_len=7937 > rem=7149 at off=0, parsed=[]`

## VN_NEG_48.mp4
- File Size: `48545679` bytes (`46.30 MiB`)
- SHA-256: `D1D098B094D507ACF1247A25AF855D8EE2CD518CB27363F282B774DE31354942` (Matches metadata CSV: `True`)
- Container format duration (`ffprobe`): `281.505624` s
- Video stream: codec=`h264` `1920x1080`, `r_frame_rate=30/1`, `avg_frame_rate=30/1`, `nb_frames=None`, `duration=86.566667` s
- Audio stream: codec=`aac`, `sample_rate=44100`, `nb_frames=None`, `duration=281.505624` s
- FFprobe Video packets: `2597`, Audio packets: `12122`
- Decoded Video frames (`ffprobe -show_frames`): `2534` (`first_pts=0.033333`, `last_pts=84.466667`)
- Top-level boxes count: `55` (`moof`=27, `mdat`=26, `mfra`=0)

### Top-level Box Table (head/tail + anomalous boxes)
| # | Type | Offset | End | Size | RawSize32 | Size==0 | Truncated |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | `ftyp` | `0` | `36` | `36` | `36` | `False` | `False` |
| 1 | `moov` | `36` | `1552` | `1516` | `1516` | `False` | `False` |
| 2 | `moof` | `1552` | `3244` | `1692` | `1692` | `False` | `False` |
| 3 | `mdat` | `3244` | `1337738` | `1334494` | `1334494` | `False` | `False` |
| 4 | `moof` | `1337738` | `1338962` | `1224` | `1224` | `False` | `False` |
| 5 | `mdat` | `1338962` | `2912121` | `1573159` | `1573159` | `False` | `False` |
| 49 | `mdat` | `36998124` | `40153032` | `3154908` | `3154908` | `False` | `False` |
| 50 | `moof` | `40153032` | `40155456` | `2424` | `2424` | `False` | `False` |
| 51 | `mdat` | `40155456` | `42768236` | `2612780` | `2612780` | `False` | `False` |
| 52 | `moof` | `42768236` | `42769668` | `1432` | `1432` | `False` | `False` |
| 53 | `mdat` | `42769668` | `44152997` | `1383329` | `1383329` | `False` | `False` |
| 54 | `moof` | `44152997` | `48545679` | `4392682` | `0` | `True` | `False` |

### Final Fragments (`moof` / `traf` / `tfhd` / `tfdt` / `trun` / `mdat`)
- **moof[25]**: `offset=42768236`, `end=42769668`, `raw_size32=1432`, `size_zero=False`, `mfhd_seq=26`
  - child `mfhd`: `offset=42768244`, `size=16`, `raw_size32=16`, `size_zero=False`
  - child `traf`: `offset=42768260`, `size=808`, `raw_size32=808`, `size_zero=False`
  - child `traf`: `offset=42769068`, `size=600`, `raw_size32=600`, `size_zero=False`
  - **traf track_id=1**, `offset=42768260`, `size=808`, `base_dts=1251328`
    - `tfhd`: `offset=42768268`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=42768304`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=42768324`, `size=744`, `raw_size32=744`, `size_zero=False`
    - **trun**: `offset=42768324`, `size=744`, `raw_size32=744`, `size_zero=False`, `flags=0xa05`, `declared_samples=90`, `parsed_samples=90`, `data_offset_rel=1440`, `data_offset_abs=42769676`, `sample_size_sum=1335359`
  - **traf track_id=2**, `offset=42769068`, `size=600`, `base_dts=3593662`
    - `tfhd`: `offset=42769076`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=42769112`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=42769132`, `size=536`, `raw_size32=536`, `size_zero=False`
    - **trun**: `offset=42769132`, `size=536`, `raw_size32=536`, `size_zero=False`, `flags=0x201`, `declared_samples=129`, `parsed_samples=129`, `data_offset_rel=1336799`, `data_offset_abs=44105035`, `sample_size_sum=47962`
- **moof[26]**: `offset=44152997`, `end=48545679`, `raw_size32=0`, `size_zero=True`, `mfhd_seq=27`
  - child `mfhd`: `offset=44153005`, `size=16`, `raw_size32=16`, `size_zero=False`
  - child `traf`: `offset=44153021`, `size=592`, `raw_size32=592`, `size_zero=False`
  - child `traf`: `offset=44153613`, `size=4392066`, `raw_size32=0`, `size_zero=True`
  - **traf track_id=1**, `offset=44153021`, `size=592`, `base_dts=1297408`
    - `tfhd`: `offset=44153029`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=44153065`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=44153085`, `size=528`, `raw_size32=528`, `size_zero=False`
    - **trun**: `offset=44153085`, `size=528`, `raw_size32=528`, `size_zero=False`, `flags=0xa05`, `declared_samples=63`, `parsed_samples=63`, `data_offset_rel=34648`, `data_offset_abs=44187645`, `sample_size_sum=1204667`
  - **traf track_id=2**, `offset=44153613`, `size=4392066`, `base_dts=3725758`
    - `tfhd`: `offset=44153621`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=44153657`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=44153677`, `size=4392002`, `raw_size32=0`, `size_zero=True`
    - **trun**: `offset=44153677`, `size=4392002`, `raw_size32=0`, `size_zero=True`, `flags=0x201`, `declared_samples=8485`, `parsed_samples=8485`, `data_offset_rel=1239315`, `data_offset_abs=45392312`, `sample_size_sum=3152261`

### All-Packet AVCC Integrity Sweep (`ffprobe` `2597` video packets)
- Invalid AVCC video packets count: `63`
  - `pkt_idx_0=2534` (`1-based=#2535`), `pos=44187645`, `size=211712`, `pts_time=84.500000`, detail: `nal_len=4356936 > rem=211708 at off=0, parsed=[]`
  - `pkt_idx_0=2535` (`1-based=#2536`), `pos=44399357`, `size=9916`, `pts_time=84.633333`, detail: `nal_len=943076661 > rem=9912 at off=0, parsed=[]`
  - `pkt_idx_0=2536` (`1-based=#2537`), `pos=44409273`, `size=4125`, `pts_time=84.533333`, detail: `nal_len=3588091082 > rem=4121 at off=0, parsed=[]`
  - `pkt_idx_0=2537` (`1-based=#2538`), `pos=44413398`, `size=4446`, `pts_time=84.566667`, detail: `nal_len=1937757395 > rem=4442 at off=0, parsed=[]`
  - `pkt_idx_0=2538` (`1-based=#2539`), `pos=44417844`, `size=5447`, `pts_time=84.600000`, detail: `nal_len=3991047396 > rem=5443 at off=0, parsed=[]`
  - `pkt_idx_0=2539` (`1-based=#2540`), `pos=44423291`, `size=37681`, `pts_time=84.766667`, detail: `nal_len=1770180995 > rem=37677 at off=0, parsed=[]`
  - `pkt_idx_0=2540` (`1-based=#2541`), `pos=44460972`, `size=6135`, `pts_time=84.666667`, detail: `nal_len=576045228 > rem=6131 at off=0, parsed=[]`
  - `pkt_idx_0=2541` (`1-based=#2542`), `pos=44467107`, `size=7084`, `pts_time=84.700000`, detail: `nal_len=4094950121 > rem=7080 at off=0, parsed=[]`
  - `pkt_idx_0=2542` (`1-based=#2543`), `pos=44474191`, `size=5202`, `pts_time=84.733333`, detail: `nal_len=4232256200 > rem=5198 at off=0, parsed=[]`
  - `pkt_idx_0=2543` (`1-based=#2544`), `pos=44479393`, `size=80034`, `pts_time=84.900000`, detail: `nal_len=2684361090 > rem=80030 at off=0, parsed=[]`

## VN_POS_28.mp4
- File Size: `17181663` bytes (`16.39 MiB`)
- SHA-256: `6A5ECA4C5A59DF3A142725F74EF4F316BBAF985AC95471C8F828431359EAE21B` (Matches metadata CSV: `True`)
- Container format duration (`ffprobe`): `320.538367` s
- Video stream: codec=`h264` `1920x1080`, `r_frame_rate=30/1`, `avg_frame_rate=30/1`, `nb_frames=None`, `duration=33.866667` s
- Audio stream: codec=`aac`, `sample_rate=44100`, `nb_frames=None`, `duration=320.538367` s
- FFprobe Video packets: `1016`, Audio packets: `13803`
- Decoded Video frames (`ffprobe -show_frames`): `991` (`first_pts=0.033333`, `last_pts=33.033333`)
- Top-level boxes count: `19` (`moof`=9, `mdat`=8, `mfra`=0)

### Top-level Box Table (head/tail + anomalous boxes)
| # | Type | Offset | End | Size | RawSize32 | Size==0 | Truncated |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | `ftyp` | `0` | `36` | `36` | `36` | `False` | `False` |
| 1 | `moov` | `36` | `1564` | `1528` | `1528` | `False` | `False` |
| 2 | `moof` | `1564` | `5496` | `3932` | `3932` | `False` | `False` |
| 3 | `mdat` | `5496` | `1478593` | `1473097` | `1473097` | `False` | `False` |
| 4 | `moof` | `1478593` | `1481425` | `2832` | `2832` | `False` | `False` |
| 5 | `mdat` | `1481425` | `2905429` | `1424004` | `1424004` | `False` | `False` |
| 13 | `mdat` | `7169762` | `9454881` | `2285119` | `2285119` | `False` | `False` |
| 14 | `moof` | `9454881` | `9456065` | `1184` | `1184` | `False` | `False` |
| 15 | `mdat` | `9456065` | `10991059` | `1534994` | `1534994` | `False` | `False` |
| 16 | `moof` | `10991059` | `10992067` | `1008` | `1008` | `False` | `False` |
| 17 | `mdat` | `10992067` | `12063429` | `1071362` | `1071362` | `False` | `False` |
| 18 | `moof` | `12063429` | `17181663` | `5118234` | `0` | `True` | `False` |

### Final Fragments (`moof` / `traf` / `tfhd` / `tfdt` / `trun` / `mdat`)
- **moof[7]**: `offset=10991059`, `end=10992067`, `raw_size32=1008`, `size_zero=False`, `mfhd_seq=8`
  - child `mfhd`: `offset=10991067`, `size=16`, `raw_size32=16`, `size_zero=False`
  - child `traf`: `offset=10991083`, `size=560`, `raw_size32=560`, `size_zero=False`
  - child `traf`: `offset=10991643`, `size=424`, `raw_size32=424`, `size_zero=False`
  - **traf track_id=1**, `offset=10991083`, `size=560`, `base_dts=477184`
    - `tfhd`: `offset=10991091`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=10991127`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=10991147`, `size=496`, `raw_size32=496`, `size_zero=False`
    - **trun**: `offset=10991147`, `size=496`, `raw_size32=496`, `size_zero=False`, `flags=0xa05`, `declared_samples=59`, `parsed_samples=59`, `data_offset_rel=1016`, `data_offset_abs=10992075`, `sample_size_sum=1039906`
  - **traf track_id=2**, `offset=10991643`, `size=424`, `base_dts=1370558`
    - `tfhd`: `offset=10991651`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=10991687`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=10991707`, `size=360`, `raw_size32=360`, `size_zero=False`
    - **trun**: `offset=10991707`, `size=360`, `raw_size32=360`, `size_zero=False`, `flags=0x201`, `declared_samples=85`, `parsed_samples=85`, `data_offset_rel=1040922`, `data_offset_abs=12031981`, `sample_size_sum=31448`
- **moof[8]**: `offset=12063429`, `end=17181663`, `raw_size32=0`, `size_zero=True`, `mfhd_seq=9`
  - child `mfhd`: `offset=12063437`, `size=16`, `raw_size32=16`, `size_zero=False`
  - child `traf`: `offset=12063453`, `size=288`, `raw_size32=288`, `size_zero=False`
  - child `traf`: `offset=12063741`, `size=5117922`, `raw_size32=0`, `size_zero=True`
  - **traf track_id=1**, `offset=12063453`, `size=288`, `base_dts=507392`
    - `tfhd`: `offset=12063461`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=12063497`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=12063517`, `size=224`, `raw_size32=224`, `size_zero=False`
    - **trun**: `offset=12063517`, `size=224`, `raw_size32=224`, `size_zero=False`, `flags=0xa05`, `declared_samples=25`, `parsed_samples=25`, `data_offset_rel=49928`, `data_offset_abs=12113357`, `sample_size_sum=468349`
  - **traf track_id=2**, `offset=12063741`, `size=5117922`, `base_dts=1457598`
    - `tfhd`: `offset=12063749`, `size=36`, `raw_size32=36`, `size_zero=False`
    - `tfdt`: `offset=12063785`, `size=20`, `raw_size32=20`, `size_zero=False`
    - `trun`: `offset=12063805`, `size=5117858`, `raw_size32=0`, `size_zero=True`
    - **trun**: `offset=12063805`, `size=5117858`, `raw_size32=0`, `size_zero=True`, `flags=0x201`, `declared_samples=12381`, `parsed_samples=12381`, `data_offset_rel=518277`, `data_offset_abs=12581706`, `sample_size_sum=4599535`

### All-Packet AVCC Integrity Sweep (`ffprobe` `1016` video packets)
- Invalid AVCC video packets count: `25`
  - `pkt_idx_0=991` (`1-based=#992`), `pos=12113357`, `size=91502`, `pts_time=33.066667`, detail: `nal_len=5067892 > rem=91498 at off=0, parsed=[]`
  - `pkt_idx_0=992` (`1-based=#993`), `pos=12204859`, `size=28452`, `pts_time=33.200000`, detail: `nal_len=943076661 > rem=28448 at off=0, parsed=[]`
  - `pkt_idx_0=993` (`1-based=#994`), `pos=12233311`, `size=7427`, `pts_time=33.100000`, detail: `nal_len=585484238 > rem=7423 at off=0, parsed=[]`
  - `pkt_idx_0=994` (`1-based=#995`), `pos=12240738`, `size=7996`, `pts_time=33.133333`, detail: `nal_len=2615598216 > rem=7992 at off=0, parsed=[]`
  - `pkt_idx_0=995` (`1-based=#996`), `pos=12248734`, `size=519`, `pts_time=33.166667`, detail: `nal_len=362049674 > rem=515 at off=0, parsed=[]`
  - `pkt_idx_0=996` (`1-based=#997`), `pos=12249253`, `size=38062`, `pts_time=33.333333`, detail: `nal_len=50331651 > rem=38058 at off=0, parsed=[]`
  - `pkt_idx_0=997` (`1-based=#998`), `pos=12287315`, `size=10021`, `pts_time=33.233333`, detail: `nal_len=2136258586 > rem=10017 at off=0, parsed=[]`
  - `pkt_idx_0=998` (`1-based=#999`), `pos=12297336`, `size=11788`, `pts_time=33.266667`, detail: `nal_len=2200520416 > rem=11784 at off=0, parsed=[]`
  - `pkt_idx_0=999` (`1-based=#1000`), `pos=12309124`, `size=9888`, `pts_time=33.300000`, detail: `nal_len=436893385 > rem=9884 at off=0, parsed=[]`
  - `pkt_idx_0=1000` (`1-based=#1001`), `pos=12319012`, `size=32523`, `pts_time=33.466667`, detail: `nal_len=200697203 > rem=32519 at off=0, parsed=[]`

---

# Verified `+8B` `trun.data_offset` & Nested `mdat`/`mfra` Audit (`VN_NEG_48.mp4` & `VN_POS_28.mp4`)

## VN_NEG_48.mp4
- Final `moof` @ `44152997` (`raw_size32=0`); nested `mdat` @ `44187645` (header hex `00427b486d646174`, declared `size=4356936`, ends `48544581`); followed at `48544581` by `mfra` (`size=1098`, `end=48545679` == `file_size 48545679`: `True`).
- Video `trun` (`offset=44153085`, `63` samples, `sample_size_sum=1204667`, `data_offset_rel=34648`, `data_offset_abs=44187645`).
- Notice `trun.data_offset_abs` (`44187645`) equals `mdat` box start (`44187645`), missing the 8-byte `mdat` header! First 4 bytes read as AVCC NAL length = `0x00427b48` (`4356936` — exact FFmpeg error `Invalid NAL unit size (4356936 > ...)`).
- In-memory `+0B` AVCC valid: **`0/63`**. In-memory **`+8B` shifted AVCC valid: `62/63`**.
- Final shifted video sample (`#62` 0-based / `#63` 1-based) starts at `45244870` with declared size `147450` bytes, leaving only `147442` bytes before audio `trun.data_offset_abs=45392312` (**short by `8` bytes!** Failure detail: `[(62, 45244870, 147450, 'nal_len=338884 > rem=147446 at off=0')]`).
## VN_POS_28.mp4
- Final `moof` @ `12063429` (`raw_size32=0`); nested `mdat` @ `12113357` (header hex `004d54746d646174`, declared `size=5067892`, ends `17181249`); followed at `17181249` by `mfra` (`size=414`, `end=17181663` == `file_size 17181663`: `True`).
- Video `trun` (`offset=12063517`, `25` samples, `sample_size_sum=468349`, `data_offset_rel=49928`, `data_offset_abs=12113357`).
- Notice `trun.data_offset_abs` (`12113357`) equals `mdat` box start (`12113357`), missing the 8-byte `mdat` header! First 4 bytes read as AVCC NAL length = `0x004d5474` (`5067892` — exact FFmpeg error `Invalid NAL unit size (5067892 > ...)`).
- In-memory `+0B` AVCC valid: **`0/25`**. In-memory **`+8B` shifted AVCC valid: `24/25`**.
- Final shifted video sample (`#24` 0-based / `#25` 1-based) starts at `12577586` with declared size `4128` bytes, leaving only `4120` bytes before audio `trun.data_offset_abs=12581706` (**short by `8` bytes!** Failure detail: `[(24, 12577586, 4128, 'nal_len=25457 > rem=4124 at off=0')]`).
