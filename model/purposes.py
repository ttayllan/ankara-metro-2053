"""Why people travel. Every resident's motorised trips are split into work, school, university, health and other, each with its own destinations, length, car use and hours.

Shares and lengths: Istanbul's 2006 household survey, the only one of a large Turkish city found with motorised trips by purpose (work 43.5%, education 15%, other from home 29.5%, not from home 11.9%;
12.7, 9.2, 9.9 and 10.5 km against 11.2 on average). In Samsun's survey the car takes 39% of motorised trips to work and 54% of other trips; that difference comes from who has the car at hand. Contracted minibuses (servis) carry 12% of Ankara's motorised trips (its 2013 survey)."""
import numpy as np
NAMES = ["work", "school", "university", "health", "other"]
SHARE = np.array([.435, .10, .05, .07, .345])          # health from hospital visits: about 150,000 patients on a weekday and their companions; trips not from home are counted with other
SERVIS = np.array([.17, .45, 0., 0., 0.])              # taken by contracted minibuses, out of rail's reach; at industrial zones more, elsewhere less (P["industry_weight"] in model.py)
CAR = np.array([.88, .42, .47, 1., 1.])                # chance that someone from a household with a car can go by car, at the wheel or as a passenger; set so that 13% of today's rail riders come to the station by car, as in the 2007 survey
KM = np.array([1.13, .60, 1.26, 1.0, .90])             # length against the average trip
WEEKDAY = np.array([.93, 1., .95, .93, .72])           # share of a week's trips made from Monday to Friday
OPEN = SHARE * (1 - SERVIS)                            # trips that choose between rail, car and bus
def lengths(): return KM / (KM @ SHARE)
# when trips start: (share, middle of the wave in minutes from midnight, spread, part of the rush hour?), out and back
WAVES = dict(
    weekday=[(((.80, 465, 42, 1), (.14, 620, 80, 0), (.06, 930, 80, 0)), ((.76, 1070, 55, 1), (.10, 930, 70, 0), (.14, 1215, 90, 0))),
             (((.72, 472, 25, 1), (.28, 760, 45, 0)), ((.30, 770, 45, 0), (.70, 945, 50, 0))),
             (((.45, 525, 45, 0), (.55, 720, 110, 0)), ((.35, 810, 80, 0), (.65, 1010, 90, 0))),
             (((.62, 545, 70, 0), (.30, 765, 70, 0), (.08, 1080, 80, 0)), ((.35, 710, 70, 0), (.50, 895, 80, 0), (.15, 1155, 80, 0))),
             (((.17, 570, 70, 0), (.58, 825, 130, 0), (.25, 1095, 80, 0)), ((.10, 660, 60, 0), (.50, 1000, 120, 0), (.40, 1200, 90, 0)))],
    weekend=[(((.70, 510, 60, 0), (.30, 780, 150, 0)), ((.30, 960, 120, 0), (.70, 1120, 90, 0))),
             (((.55, 780, 150, 0), (.45, 960, 170, 0)), ((.45, 1000, 150, 0), (.55, 1140, 130, 0))),
             (((.55, 780, 150, 0), (.45, 960, 170, 0)), ((.45, 1000, 150, 0), (.55, 1140, 130, 0))),
             (((.60, 660, 130, 0), (.40, 870, 130, 0)), ((.45, 840, 120, 0), (.55, 1050, 130, 0))),
             (((.52, 790, 140, 0), (.48, 970, 160, 0)), ((.42, 1000, 150, 0), (.58, 1150, 125, 0)))])
def curve(waves, t, peak=1.):
    """Shares of trips starting at the minutes t; peak scales the rush-hour waves."""
    rush = min(sum(a for a, _, _, r in waves if r) * peak, .97); rest = sum(a for a, _, _, r in waves if not r); one = sum(a for a, _, _, r in waves if r) or 1.
    v = sum((a / one * rush if r else a * (1 - rush) / rest) * np.exp(-.5 * ((t - m) / s) ** 2) / s for a, m, s, r in waves); v = np.where(t > 1418, 0, v); return v / v.sum()
