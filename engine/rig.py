"""Hierarchical skeleton data + pose interpolation (FK). IK/foot-lock: planned, not faked."""
JOINTS=["root","pelvis","spine","chest","neck","head","l_shoulder","l_elbow","l_wrist","l_hand","r_shoulder","r_elbow","r_wrist","r_hand","l_hip","l_knee","l_ankle","l_foot","r_hip","r_knee","r_ankle","r_foot"]
PARENT={"pelvis":"root","spine":"pelvis","chest":"spine","neck":"chest","head":"neck","l_shoulder":"chest","l_elbow":"l_shoulder","l_wrist":"l_elbow","l_hand":"l_wrist","r_shoulder":"chest","r_elbow":"r_shoulder","r_wrist":"r_elbow","r_hand":"r_wrist","l_hip":"pelvis","l_knee":"l_hip","l_ankle":"l_knee","l_foot":"l_ankle","r_hip":"pelvis","r_knee":"r_hip","r_ankle":"r_knee","r_foot":"r_ankle"}
def smoothstep(t): return t*t*(3-2*t)
def interpolate_pose(a,b,t):
    t=smoothstep(max(0,min(1,t))); out={}
    for j in JOINTS:
        va,vb=a.get(j,0.0),b.get(j,0.0); out[j]=va+(vb-va)*t
    return out
POSES={"idle":{},"reach":{"r_shoulder":-55,"r_elbow":-12,"spine":6,"head":4},"walk":{"l_hip":22,"r_hip":-22,"l_shoulder":-16,"r_shoulder":16},"surprise":{"head":-6,"l_shoulder":-120,"r_shoulder":120}}
