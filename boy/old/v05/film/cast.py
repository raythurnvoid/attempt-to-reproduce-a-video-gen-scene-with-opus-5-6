"""The three people of the film: one design each, used in every shot. All numbers are the sculptor's own, in metres, in head space."""

DAD = dict(
    skull=((0, .036, .046), (.110, .124, .100)), face=((0, -.004, -.037), (.0985, .087, .109)), soft=.036,
    jaw=((.0475, .006, -.084), (.022, -.054, -.139), .032, .026), chin=((0, -.072, -.142), (.035, .027, .023)), chin_soft=.026, jaw_soft=.050,
    cheek=((.049, -.0540, -.034), (.040, .035, .041)), cheek_soft=.038, muzzle=((0, -.070, -.096), (.044, .030, .030)), muzzle_soft=.036,
    brow=((.036, -.070, .036), (.040, .016, .018)), neck=((0, .030, -.110), (0, .046, -.330), .058, .063),
    nose_bridge=((0, -.058, .034), (0, -.1125, -.035), .0110, .0106), nose_tip=((0, -.1220, -.0495), (.0162, .0184, .0160)), nose_soft=.018, wing_soft=.0105,
    nose_wing=((.0174, -.1010, -.0540), (.0098, .0130, .0096)), nostril=((.0098, -.1195, -.0628), (.0052, .0085, .0038)), wall=.74,
    eye=dict(at=(.0474, .0004, 0.), ball=.0345, turn=7, inner=(-44, -3), outer=(47, 1), up=28, low=31, up_shape=(.47, .50), low_shape=(.53, .55), close=-12, happy=12, wide=12, fold=8, fold_deep=.0006, fold_full=.0, bag=.0007, bag_deep=.0007, lid_soft=.018, lid_full=.85, field=(.0315, .038, .035, .031)),
    mouth=dict(z=-.0935, half=.0370, upper=.0074, lower=.0124, corner=-.0010, full=.0056, teeth_down=.45, low_top=.0052, teeth_back=.0026, teeth_wide=.95, teeth_arc=.0075),
    brows=dict([('in', (.019, .047)), ('top', (.048, .055)), ('out', (.083, .038))]),
    ear=dict(at=(.024, -.020), size=.088, wide=.80, stand=46, tilt=8), jaw_open=24, smile=(.016, .029), end=1.62, grow=1.06)

MUM = dict(
    skull=((0, .032, .044), (.096, .111, .103)), face=((0, -.004, -.034), (.089, .084, .097)), soft=.034,
    jaw=((.042, .006, -.077), (.0190, -.0520, -.1180), .0295, .0215), chin=((0, -.0705, -.129), (.0195, .0205, .0180)), chin_soft=.030,
    cheek=((.042, -.046, -.048), (.039, .035, .040)), cheek_soft=.036, muzzle=((0, -.072, -.088), (.033, .025, .027)), muzzle_soft=.026,
    brow=((.034, -.063, .032), (.038, .015, .018)), neck=((0, .026, -.096), (0, .040, -.300), .043, .060),
    nose_bridge=((0, -.055, .030), (0, -.1090, -.036), .0096, .0086), nose_tip=((0, -.1200, -.0450), (.0120, .0146, .0112)), nose_soft=.021, wing_soft=.010,
    nose_wing=((.0122, -.1020, -.0510), (.0072, .0106, .0074)), nostril=((.0074, -.1105, -.0580), (.0052, .0082, .0042)),
    eye=dict(at=(.0455, -.0012, 0.), ball=.0310, turn=7, inner=(-47, -7), outer=(50, 6), up=28, low=26, up_shape=(.45, .70), low_shape=(.56, .84), close=-12, happy=5, wide=12, fold=6, fold_deep=.0014, fold_full=.0002, bag=.0003, bag_deep=.0, lid_soft=.012, field=(.0325, .0385, .035, .031)),
    mouth=dict(z=-.0925, chin_dip=.0012, bow=.60, half=.0340, upper=.0130, lower=.0162, corner=.0010, full=.0074, teeth_wide=.92, teeth_bow=.95, teeth_back=.0050, teeth_down=.34, teeth_arc=.0042, ends=(2.5, 3.0)),
    brows=dict([('in', (.010, .0290)), ('top', (.043, .0335)), ('out', (.074, .0260))]),
    ear=dict(at=(.024, -.018), size=.068, stand=30, tilt=10), jowl=.005, nose_lift=.0045, jaw_open=25, smile=(.014, .025), end=1.62)

BOY = dict(
    skull=((0, .036, .050), (.114, .126, .107)), face=((0, -.004, -.028), (.100, .087, .095)), soft=.036,
    jaw=((.047, .006, -.066), (.0290, -.0480, -.1165), .0285, .0225), chin=((0, -.0700, -.1350), (.0215, .0180, .0165)), jowl=.012, chin_soft=.036,
    cheek=((.049, -.050, -.043), (.040, .034, .038)), cheek_soft=.036, muzzle=((0, -.0695, -.0945), (.032, .026, .027)), muzzle_soft=.026,
    brow=((.036, -.070, .034), (.036, .014, .016)), neck=((0, .028, -.096), (0, .042, -.290), .037, .046),
    nose_bridge=((0, -.060, .028), (0, -.107, -.034), .0108, .0102), nose_tip=((0, -.1155, -.0430), (.0168, .0168, .0146)), nose_soft=.022, wing_soft=.011,
    nose_wing=((.0162, -.0998, -.0498), (.0090, .0110, .0080)), nostril=((.0088, -.1060, -.0607), (.0046, .0068, .0034)),
    eye=dict(at=(.0490, -.0012, 0.), ball=.0330, turn=7, inner=(-46, -5), outer=(52, 3), up=27, low=27, up_shape=(.47, .68), low_shape=(.54, .80), close=-12, happy=3, wide=12, fold=7, fold_deep=.0014, fold_full=.0003, bag=.0003, bag_deep=.0, lid_soft=.012, field=(.0340, .038, .035, .031)),
    mouth=dict(z=-.0965, chin_dip=.0010, dip=.0006, bow=.45, half=.0285, upper=.0074, lower=.0118, corner=.0002, full=.0046, teeth_wide=1.00, teeth_bow=.95, teeth_back=.0032, teeth_arc=.0036, ends=(4.2, 3.6), low_back=.0040, low_wide=.84, low_top=.0012, teeth_down=.24),
    brows=dict([('in', (.018, .0350)), ('top', (.050, .0360)), ('out', (.080, .0250))]),
    ear=dict(at=(.029, -.035), size=.077, stand=43, tilt=8), jaw_open=26, smile=(.015, .027), end=1.62)

PEOPLE = dict(dad=DAD, mum=MUM, boy=BOY)

# How each head is painted: skin, lips, eyes, lashes and brows.
LOOK = dict(
    dad=dict(skin='#bf7b6c', lips='#a54e49', lip_rough=.46, cheeks=.62, nose=.50, beard='#725551', beard_paint=.42, beard_hair='#6a4b47', lids=(1., .93, .92), liner=.80, line='#542523', eye=dict(iris=.425, pupil=.46, dark='#170a08', light='#472418', white='#efe9e4', bulge=.030, soft=.85),
             lash=dict(up=64, low=2, long=.0020, short=.0010, curl=.45, thick=.00018), brow=dict(count=1300, high=.0054, long=.0108, thick=.00021, stand=.0010, color='#33252a', paint=.70)),
    mum=dict(skin='#e2aaa4', lids=(.97, .82, .80), lips='#c96f76', liner=1., liner_wide=.0021, line='#563035', cheeks=.55, nose=.28, lip_rough=.24, eye=dict(iris=.455, pupil=.44, dark='#464d58', light='#8b94a2', white='#e8dfd9', bulge=.030, glow=.05, soft=.25),
             lash=dict(up=110, low=24, long=.0078, short=.0030, curl=.80, thick=.00020), brow=dict(count=1100, high=.0042, long=.0092, thick=.00012, stand=.0010, color='#bd9384', paint=.18, start=.20)),
    boy=dict(skin='#d8988e', lids=(.97, .84, .81), lips='#cc8076', liner=1., liner_wide=.0027, line='#4d2522', cheeks=.50, nose=.24, freckles=1.15, eye=dict(iris=.480, pupil=.42, dark='#28100a', light='#8c4022', white='#e8ddd6', bulge=.030, glow=.05, soft=.35),
             lash=dict(up=70, low=22, long=.0052, short=.0022, curl=.6, thick=.00026), brow=dict(count=1250, high=.0058, long=.0098, thick=.00016, stand=.0009, color='#86543f', paint=.40)))
