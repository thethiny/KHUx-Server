# KHUx v1.0.1 API action map

The 145 actions of the v1.0.1 client (`server_api.json` in the APK: the index is the action id), how the server
routes them (`src/app.py` `V1_PATH_MAP` / `V1_METHOD_OVERRIDES`) and which handler answers (`src/handlers.py`
`@register(N)`).

- **Sent**: whether the 1.0.1 client ever calls the action (some builders have no caller).
- **Retried**: whether the client re-sends the same request (same `ruv`) after an error dialog for an HTTP-error
  reply (`handlers.NON_RETRYABLE`).
  - Only non-retried actions may answer HTTP 400 + `ret.error`.
  - A retried action that cannot be answered gets `ret.sessionTO`, which sends the client back to the title
    (`handlers.client_error`).
  - A reply the client cannot parse is re-sent for every action.

| Id | Method | Path | Sent | Retried | Handler |
|---|---|---|---|---|---|
| 0 | PUT | `/system/status` | yes | - | `app.system_status` (handshake) |
| 1 | GET | `/user` | yes | yes | `handle_user` |
| 2 | GET | `/user/start` | yes | no | `handle_user_start` |
| 3 | GET | `/user/detail` | yes | no | `handle_user_detail` |
| 4 | GET | `/user/profile` | yes | no | `handle_user_profile` |
| 5 | GET | `/user/chat` | yes | yes | `handle_user_chat` |
| 6 | GET | `/user/stone` | yes | yes | `handle_user_stone` |
| 7 | GET | `/user/shop` | yes | yes | `handle_user_shop` |
| 8 | GET | `/user/birthday` | never | yes | `handle_user_birthday` |
| 9 | GET | `/user/sphere` | yes | yes | `handle_user_sphere` |
| 10 | GET | `/user/keyblade` | yes | yes | `handle_user_keyblade` |
| 11 | GET | `/user/skill` | yes | yes | `handle_user_skill` |
| 12 | GET | `/user/item` | never | yes | `handle_user_item` |
| 13 | GET | `/user/medal` | yes | yes | `handle_user_medal` |
| 14 | GET | `/user/material` | yes | yes | `handle_user_material` |
| 15 | GET | `/user/album` | yes | yes | `handle_user_album` |
| 16 | GET | `/user/title` | yes | yes | `handle_user_title` |
| 17 | GET | `/user/support` | yes | yes | `handle_user_support` |
| 18 | GET | `/user/present` | yes | yes | `handle_user_present` |
| 19 | GET | `/user/avatar` | never | yes | `handle_user_avatar` |
| 20 | GET | `/user/avatar/all` | yes | yes | `handle_user_avatar_all` |
| 21 | GET | `/user/avatar/parts` | yes | yes | `handle_user_avatar_parts` |
| 22 | GET | `/payment/info` | yes | yes | `handle_payment_info` |
| 23 | GET | `/system/need/url` | yes | yes | `handle_need_url` |
| 24 | GET | `/system/coppa` | yes | yes | `handle_coppa` |
| 25 | GET | `/system/master` | yes | yes | `handle_master` |
| 26 | GET | `/system/resource` | yes | yes | `handle_resource` |
| 27 | GET | `/system/resourceEv` | yes | yes | `handle_resource_ev` |
| 28 | POST | `/system/information/list` | never | yes | `handle_information_list` |
| 29 | POST | `/system/information/list/151203` | yes | yes | `handle_information_popups` |
| 30 | POST | `/system/information/detail` | never | yes | `handle_information_detail` |
| 31 | POST | `/system/serialcode` | yes | no | `handle_serialcode` |
| 32 | GET | `/system/serialcode/campaign` | yes | yes | `handle_serialcode_campaign` |
| 33 | GET | `/system/invitecode` | yes | no | `handle_invitecode` |
| 34 | POST | `/system/push/regist` | yes | no | `handle_push_regist` |
| 35 | POST | `/system/push/help` | yes | no | `handle_push_help` |
| 36 | POST | `/user/update` | yes | no | `handle_name_update` |
| 37 | POST | `/user/gender/update` | never | yes | `handle_gender_update` |
| 38 | POST | `/user/playstyle/update` | yes | yes | `handle_play_style_update` |
| 39 | POST | `/user/title/update` | yes | yes | `handle_user_title_update` |
| 40 | POST | `/user/birthday/create` | never | yes | `handle_user_birthday` |
| 41 | POST | `/user/avatar/update` | yes | no | `handle_avatar_update` |
| 42 | POST | `/user/sphere/update` | yes | yes | `handle_sphere_update` |
| 43 | POST | `/user/keyblade/update` | yes | yes | `handle_keyblade_update` |
| 44 | POST | `/user/medal/lock` | yes | yes | `handle_medal_lock` |
| 45 | POST | `/user/support/update` | yes | yes | `handle_user_support_update` |
| 46 | POST | `/medal/skill/update` | never | yes | `handle_medal_skill_update` |
| 47 | POST | `/user/present/receive` | yes | no | `handle_present_receive` |
| 48 | POST | `/user/material/sell` | yes | yes | `handle_material_sell` |
| 49 | POST | `/user/medal/sell` | yes | yes | `handle_medal_sell` |
| 50 | POST | `/skill/sell` | never | yes | `handle_skill_sell` |
| 51 | POST | `/keyblade/burst/max` | yes | no | `handle_keyblade_burst_max` |
| 52 | POST | `/keyblade/enhance` | yes | yes | `handle_keyblade_enhance` |
| 53 | POST | `/user/medal/enhance` | yes | yes | `handle_medal_enhance` |
| 54 | POST | `/user/medal/evolve` | yes | yes | `handle_medal_evolve` |
| 55 | POST | `/skill/evolve` | never | yes | `handle_skill_evolve` |
| 56 | GET | `/mypage` | yes | yes | `handle_mypage` |
| 57 | POST | `/user/sphere/check` | yes | yes | `handle_sphere_check` |
| 58 | GET | `/login/token` | yes | - | `app.login_token` (handshake) |
| 59 | POST | `/login` | yes | yes | `handle_login` |
| 60 | POST | `/login/bonus` | yes | yes | `handle_login_bonus` |
| 61 | POST | `/tutorial/user/create` | yes | yes | `handle_tutorial_user_create` |
| 62 | POST | `/tutorial/progress` | yes | no | `handle_tutorial_progress` |
| 63 | POST | `/tutorial/clear` | yes | yes | `handle_tutorial_clear` |
| 64 | GET | `/tutorial/status` | yes | yes | `handle_tutorial_status` |
| 65 | PUT | `/tutorial/status` | yes | yes | `handle_tutorial_status_put` |
| 66 | POST | `/shop/medal/max` | yes | yes | `handle_shop_medal_max` |
| 67 | POST | `/shop/ap/recover` | yes | no | `handle_shop_ap_recover` |
| 68 | POST | `/user/sphere/buy` | yes | yes | `handle_sphere_buy` |
| 69 | POST | `/union/change` | yes | no | `handle_union_change` |
| 70 | GET | `/gacha/list` | yes | yes | `handle_gacha_list` |
| 71 | POST | `/gacha/draw` | yes | no | `handle_gacha_draw` |
| 72 | POST | `/purchase/prepare` | yes | no | `handle_purchase_prepare` |
| 73 | POST | `/purchase/finish` | yes | yes | `handle_purchase_finish` |
| 74 | POST | `/party/create` | yes | no | `handle_party_create` |
| 75 | POST | `/party/update` | yes | no | `handle_party_update` |
| 76 | PUT | `/party/notice` | yes | yes | `handle_party_notice` |
| 77 | POST | `/party/login` | yes | yes | `handle_party_login` |
| 78 | GET | `/party` | yes | no with partyId | `handle_party` |
| 79 | POST | `/party/leave` | yes | no | `handle_party_leave` |
| 80 | GET | `/party/member/list` | yes | yes | `handle_party_member_list` |
| 81 | GET | `/party/search/active` | yes | yes | `handle_party_search` |
| 82 | POST | `/party/application/160310` | yes | no | `handle_party_apply` |
| 83 | GET | `/party/application/list` | yes | yes | `handle_party_application_list` |
| 84 | POST | `/party/application/cancel` | yes | no | `handle_party_application_cancel` |
| 85 | GET | `/party/applicant/list` | yes | no | `handle_party_applicant_list` |
| 86 | POST | `/party/applicant/agree` | yes | no | `handle_party_applicant_agree` |
| 87 | POST | `/party/applicant/reject` | yes | no | `handle_party_applicant_reject` |
| 88 | POST | `/party/leader/change` | yes | no | `handle_party_leader_change` |
| 89 | POST | `/party/admin/appoint` | yes | no | `handle_party_admin_appoint` |
| 90 | POST | `/party/admin/dismiss` | yes | no | `handle_party_admin_dismiss` |
| 91 | POST | `/party/member/expel` | yes | no | `handle_party_member_expel` |
| 92 | GET | `/party/invite/search` | yes | no | `handle_party_invite_search` |
| 93 | POST | `/party/invite/offer/160310` | yes | no | `handle_party_invite_offer` |
| 94 | GET | `/party/invite/list` | yes | no | `handle_party_invite_list` |
| 95 | POST | `/party/invite/cancel` | yes | no | `handle_party_invite_cancel` |
| 96 | GET | `/party/offer/list` | yes | yes | `handle_party_offer_list` |
| 97 | POST | `/party/offer/agree` | yes | no | `handle_party_offer_agree` |
| 98 | POST | `/party/offer/reject` | yes | no | `handle_party_offer_reject` |
| 99 | GET | `/stage` | never | yes | `handle_stage_root` |
| 100 | GET | `/stage/160310` | yes | yes | `handle_stage` |
| 101 | GET | `/stage/event` | yes | yes | `handle_stage_event` |
| 102 | GET | `/stage/support/list` | yes | yes | `handle_stage_support_list` |
| 103 | POST | `/stage/start` | yes | no | `handle_stage_start` |
| 104 | POST | `/stage/retire` | yes | yes | `handle_stage_retire` |
| 105 | POST | `/stage/continue` | yes | yes | `handle_stage_continue` |
| 106 | POST | `/stage/clear` | yes | yes | `handle_stage_clear` |
| 107 | GET | `/raid` | yes | yes | `handle_raid` |
| 108 | GET | `/raid/list` | yes | yes | `handle_raid_list` |
| 109 | GET | `/raid/reward` | never | yes | `handle_raid_reward_all` |
| 110 | GET | `/raid/reward/151101` | yes | yes | `handle_raid_reward` |
| 111 | GET | `/raid/member` | yes | no | `handle_raid_member` |
| 112 | POST | `/raid/start` | yes | no | `handle_raid_start` |
| 113 | POST | `/raid/clear` | yes | yes | `handle_raid_clear` |
| 114 | GET | `/colosseum` | yes | yes | `handle_colosseum` |
| 115 | GET | `/colosseum/reward/list` | yes | yes | `handle_colosseum_reward_list` |
| 116 | POST | `/colosseum/start` | yes | no | `handle_colosseum_start` |
| 117 | POST | `/colosseum/retire` | yes | yes | `handle_colosseum_retire` |
| 118 | POST | `/colosseum/clear` | yes | yes | `handle_colosseum_clear` |
| 119 | GET | `/ranking/weekly/user` | never | yes | `handle_ranking_weekly` |
| 120 | GET | `/ranking/monthly/user` | never | yes | `handle_ranking_monthly` |
| 121 | GET | `/ranking/weekly/user/own` | never | yes | `handle_ranking_weekly_own` |
| 122 | GET | `/ranking/monthly/user/own` | never | yes | `handle_ranking_monthly_own` |
| 123 | GET | `/ranking/lux` | yes | yes | `handle_ranking_lux` |
| 124 | GET | `/ranking/lux/own` | yes | yes | `handle_ranking_lux_own` |
| 125 | GET | `/ranking/party` | yes | yes | `handle_ranking_party` |
| 126 | GET | `/ranking/party/own` | yes | yes | `handle_ranking_party_own` |
| 127 | GET | `/ranking/colosseum` | yes | yes | `handle_ranking_colosseum` |
| 128 | GET | `/ranking/colosseum/own` | yes | yes | `handle_ranking_colosseum_own` |
| 129 | GET | `/ranking/parade` | yes | yes | `handle_ranking_parade` |
| 130 | POST | `/ranking/reward/check` | yes | yes | `handle_ranking_reward_check` |
| 131 | GET | `/campaign` | yes | yes | `handle_campaign` |
| 132 | GET | `/campaign/pincode` | never | yes | `handle_pincode_status` |
| 133 | POST | `/campaign/pincode` | yes | no | `handle_pincode_create` |
| 134 | PUT | `/campaign/pincode` | yes | no | `handle_pincode_other` |
| 135 | DELETE | `/campaign/pincode` | never | yes | `handle_pincode_other` |
| 136 | PUT | `/campaign/pincode/status` | yes | no | `handle_pincode_status` |
| 137 | GET | `/user/option` | yes | yes | `handle_user_option` |
| 138 | POST | `/user/option/update` | yes | yes | `handle_user_option_update` |
| 139 | GET | `/link/members` | yes | no | `handle_link_members` |
| 140 | GET | `/user/link` | yes | yes | `handle_user_link` |
| 141 | PUT | `/user/link` | yes | no | `handle_user_link_update` |
| 142 | DELETE | `/user/link` | yes | no | default (bare `ret`) |
| 143 | PUT | `/system/uuid` | yes | no | `handle_system_uuid` |
| 144 | POST | `/user/album/challenge/update` | never | yes | `handle_album_challenge_update` |
