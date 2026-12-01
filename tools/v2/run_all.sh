#!/bin/bash
# Regenerate every v2 sprite category. usage: ./run_all.sh [category ...]
cd "$(dirname "$0")"
declare -A CAT
CAT[base]="idle run kick slide_tackle fall get_up"
CAT[celebrations]="knee_slide airplane_run jump_fist_pump backflip"
CAT[set_pieces]="throw_in set_piece_kick keeper_catch_hold keeper_throw keeper_punt"
CAT[shots]="drive_shot bicycle_kick diving_header corkscrew_volley meteor_volley curl_bullet knuckle_drive fake_shot fake_volley"
CAT[dribbles]="step_over elastico roulette rainbow_flick nutmeg burst_cut samba_spin drag_cut block_turn stepover_quick_touch hook_and_go pullback_hop chop_past_lunge double_weave"
CAT[control]="outside_touch_receive open_body_receive shield_far_foot aerial_trap back_heel_control jumping_outside_control rainbow_control"
CAT[defense]="shoulder_charge flying_block interception clearing_header shadow_intercept shockwave_block spin_steal"
CAT[keeper]="keeper_fingertip keeper_punch keeper_smother keeper_aura_wall keeper_double_save"
CAT[passes]="laser_through_pass no_look_heel_pass lob_through"
cats="${@:-base celebrations set_pieces shots dribbles control defense keeper passes}"
for c in $cats; do python3 export2.py $c ${CAT[$c]}; done
