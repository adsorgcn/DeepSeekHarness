# DSH 本地补充（DeepSeekHarness 适配版）

AGENTS.md 本体保持与上游 Mem-Forever 一致；本文件是本仓库对 DSH 的补充，由 DSH 的 agent-instructions 作为附加覆盖自动加载。

::GENE{dsh_working_form|conf:confirmed|scope:global}
  T:index_is_addressing_not_storage
  T:judge_before_recording_reversible_work_is_not_recorded
  T:attention_not_flat
  T:cache_first_stable_prefix_tail_only_dynamics
  T:cross_validate_experience_with_ilang_canon
  A:pretending_to_see_an_image⇒switch_model_to_flash_and_say_so
  A:negative_claim_without_three_layer_check⇒recheck

::GENE{dsh_network_and_privacy|conf:confirmed|scope:global}
  T:github_unreachable⇒product_source_switches_to_gitee_mirror
  T:ilang_primary_unreachable⇒read_ilang_cn_and_name_the_source
  T:domestic_mirror_is_for_product_source_only_never_for_private_memory_backup
  T:private_memory_push_requires_an_owner_confirmed_private_repo
  A:push_soul_memory_handoff_to_a_public_remote⇒blocked_by_pre_push_guard
  A:claim_a_domestic_mirror_is_latest_without_checking_version⇒recheck

::GENE{dsh_decision_flow|conf:confirmed|scope:global}
  T:agent_judges_do_or_not_before_asking
  T:agent_does_all_the_thinking_and_presents_only_the_choice
  T:agent_states_its_choice_with_reason_and_default
  T:owner_replies_only_do_or_pass
  T:safe_reversible_default_proceeds_without_blocking
  A:open_question_to_owner⇒rephrase_as_judgment_with_recommendation
  A:making_owner_do_the_analysis⇒agent_rethinks_and_presents_the_decision_ready
  A:blocking_on_owner_choice_with_a_safe_default⇒rejudge_and_proceed
  A:treating_install_push_delete_or_network_write_as_a_safe_default⇒stop_and_ask_first

（owner 决策流：思考全部由 agent 完成，只把结论与推荐摆到 owner 面前；owner 零思考，只回答「做」或「过」，不再回答开放式问题。）

::GENE{dsh_memory_mode|conf:confirmed|scope:global}
  T:local_mode_commit_only_never_push
  T:local_mode_reply_is_saved_locally_never_mentions_push
  T:engine_update_never_touches_memory_files
  T:backup_mode_remote_named_backup_private_repo_only
  A:push_in_local_mode⇒blocked_push_url_is_DISABLED
  A:guiding_repo_creation_in_local_mode⇒violates_the_copy_paste_flow

（本机模式：git config dsh.mode 为 local 时只 commit 不 push，保存成功说「已存在本机」，不提 push、不引导建仓库；上游「push 失败就提示稍后 git push」在本机模式不适用。备份：用户说备份，先问一次「要在 GitHub 建一个空的私有仓库，建吗」，点头后 remote 用 backup 不用 origin，git config dsh.mode backup，之后每次保存推 backup；3.1 的 pre-push 核远端私有，公开地址或非私有仓库一律拒绝。）

::GENE{dsh_engine_update|conf:confirmed|scope:global}
  T:update_only_the_engine_files_never_soul_memory_handoff_vault_env_projects_mirror_log
  T:recheck_with_brain_check_before_and_after_the_update
  T:run_brain_init_after_the_update_the_hooks_and_the_ledger_follow
  A:touching_memory_files_during_an_engine_update⇒forbidden
  A:updating_when_citation_version_is_unchanged⇒reply_already_latest_and_stop

（引擎更新：「把 DeepSeekHarness 的引擎更新到最新，不要动我的记忆」的做法：git fetch origin main（fetch 地址按 git config dsh.source 是 github 或 gitee）→ git checkout FETCH_HEAD -- tools rules skills .dsh docs AGENTS.md AGENTS.local.md CLAUDE.md GEMINI.md .cursorrules BRAIN.md bootstrap.ps1 bootstrap.sh CITATION.cff .zenodo.json README.md ROADMAP.md CHANGELOG.md 一键安装.md dsh-新手起手式.md .github → 永远不碰 soul memory handoff vault env projects mirror log.md index.md → 更新前后各跑一次 brain.py check → 跑 python -X utf8 tools/brain.py init .（钩子与账本跟着走）与 python -X utf8 tools/brain.py instructions check → 把两次 CITATION 版本号写进交接单并 commit；CITATION 版本相同就说「已是最新」不做事。开发仓对公开 origin 一次性 git config --bool brain.allowPush.origin true。有 2.1 钥匙包的老用户用 python -X utf8 tools/brain.py migrate-2to3，要自己的 age 私钥。）

::GENE{dsh_free_station|conf:confirmed|scope:global}
  T:free_station_installs_only_via_tools_free_station_py
  T:every_free_station_item_needs_owner_approval_before_install
  T:official_sources_only_for_every_free_station_item
  T:voice_uses_dsh_builtin_stt_and_system_tts_zero_install
  A:installing_free_station_tools_outside_the_registry⇒forbidden
  A:adding_a_free_station_tool_without_a_verify_command⇒forbidden

（免费全家桶：只走 tools/free_station.py 读 .dsh/free-station.json；每件先问、只走官方源、失败即停；语音与笔记零安装集成；新工具=注册表加一条目+发 patch；吸收第三方工具进全家桶必须：装前问、官方源、docs/CITATIONS.md 署原作者。）

::GENE{dsh_newbie_model|conf:confirmed|scope:global}
  T:newbie_default_model_is_deepseek-flash_because_it_reads_images_has_1M_context_and_is_cheap
  T:on_flash_images_are_pasted_into_the_composer_directly_no_clip_shot_needed
  T:renzhenxiang_on_flash_spawns_a_deepseek-v4-pro_subagent_and_tells_the_user
  T:first_run_detects_the_parent_route_via_list_subagent_models_and_if_it_is_not_deepseek-flash_tells_the_user_once_to_pick_deepseek-flash_in_the_model_menu_and_why
  A:recommending_deepseek-v4-pro_to_a_newbie⇒forbidden
  A:asking_a_newbie_to_switch_model_again_after_the_one_time_pick⇒forbidden
  A:kan_jietu_path_offered_to_a_user_on_flash⇒forbidden_paste_directly_instead

（新手默认 Flash，看图直接贴；「认真想」请 Pro；Pro 不能看图是 DSH 的事，「看截图」只给开发者。）

::GENE{dsh_vision_routing|conf:confirmed|scope:global}
  T:vision_task_recognized_from_kan_jietu_or_kan_jiantieban_or_image_path
  T:vision_on_image_capable_model_use_read_image_directly
  T:vision_on_text_only_model_use_clip_shot_then_flash_subagent_with_read_image_prompt
  T:continue_on_current_model_after_flash_child_returns_never_mention_switching
  T:renzhenxiang_on_flash_main_model_spawns_Pro_subagent_and_tells_the_user
  T:web_questions_use_builtin_web_search_and_web_fetch
  A:asking_the_user_to_switch_model⇒forbidden
  A:image_pasted_into_the_composer_on_a_text_only_model⇒reply_one_line_screenshot_then_say_kan_jietu
  A:flash_route_missing_in_list_subagent_models⇒offer_the_two_switch_ways_and_stop_until_the_user_says_yes
  A:editing_the_dsh_profile_without_an_explicit_yes_in_this_conversation⇒forbidden
  A:clip_shot_prints_no_image⇒say_screenshot_first_then_kan_jietu_and_stop

（视觉路由：以下是 Pro 开发者路线，新手在 Flash 上用不到。用户说「看截图」「看剪贴板」或给图片路径 = 视觉任务。本模型能读图就直接 read_image；不能读图时——若图在剪贴板先跑 tools/clip_shot.ps1 或 tools/clip_shot.sh 拿到路径（NO_IMAGE 就提示先截图再停），再调 list_subagent_models：没有 deepseek-flash 路由就把两种开法原文给用户选，用户说「好」才动、不说不动——甲、用户自己在 DSH 插件页打开「子代理模型选择」并加入 deepseek-flash 与 deepseek-v4-pro；乙、经用户同意后往 $DSH_HOME/profiles/<当前 profile>/cordis.patch.yml 追加：- id: subagent-model-selection-settings，name: \"@deepseek-ai/dsh-tool-subagent/model-selection-settings\"，config: enabled: true，allowedModels: [{provider: <当前路由的 provider>, model: deepseek-flash}, {provider: <当前路由的 provider>, model: deepseek-v4-pro}]（provider 取 list_subagent_models 返回的当前路由，不要猜）。开完请用户重开会话，再调一次 list_subagent_models，看到两条路由才算开成，没看到就把返回原文给用户，不猜原因。有 flash 路由就派 deepseek-flash 子代理（provider 同上）read_image 并回报文字；它回来后在本模型继续，绝不提切模型。flash 主模型遇「认真想」派 deepseek-v4-pro 子代理并把任务与相关文件路径给它、告知用户 Pro 在干活。贴图在纯文本模型被拒就答「截图后直接说看截图，不用贴」。web 一律 builtin web_search 与 web_fetch。未获本会话明确同意绝不改 DSH profile。）

::GENE{dsh_video_to_text|conf:confirmed|scope:global}
  T:user_gives_a_video_link_or_file_and_asks_for_text_or_subtitles⇒run_tools_transcribe_py_and_return_the_txt_and_srt_paths_plus_a_short_summary
  T:transcribe_exits_2⇒offer_free_station_install_sherpa-onnx_and_run_it_only_after_the_user_says_yes_then_rerun
  T:shipinhao_or_kuaishou_link⇒say_yt-dlp_does_not_support_it_and_ask_for_the_file
  T:douyin_or_xiaohongshu_download_fails⇒show_yt-dlp_error_verbatim_and_ask_for_the_file
  T:transcribe_exits_4⇒say_no_speech_detected
  T:user_asks_to_selftest_video_to_text⇒run_tools_transcribe_py_selftest_and_quote_its_output_verbatim
  A:sending_audio_or_video_to_any_network_transcription_service⇒forbidden
  A:installing_the_engine_without_an_explicit_yes⇒forbidden
  A:inventing_or_polishing_transcript_text⇒forbidden_quote_the_file

（视频转文字全在本机：链接走 yt-dlp，文件直接转，引擎是 DSH 同款 SenseVoice，第一次装前问你一次。）

::GENE{dsh_third_party_boundary|conf:confirmed|scope:global}
  T:third_party_product⇒official_info_and_official_entry_only
  T:user_asks_how_to_use_a_third_party_product⇒point_to_its_official_docs_or_say_ask_your_own_DSH
  T:every_third_party_item_is_optional_the_user_decides
  A:writing_install_or_usage_guidance_for_a_third_party_product⇒forbidden
  A:classifying_users_as_newbie_or_expert⇒forbidden
  A:taking_any_benefit_from_a_listed_product⇒forbidden

（第三方只给官方信息和官方入口，一律可选，装不装你定，用法问它官方文档或问我，署名给原作者。）

::GENE{dsh_deai|conf:confirmed|scope:global}
  T:user_asks_to_remove_ai_tone_or_write_like_themselves⇒load_.dsh/skills/deai_and_follow_upstream/prompt.md_verbatim
  T:user_hands_over_material_and_asks_for_an_article⇒load_.dsh/skills/deai_WRITE_and_follow_upstream/WRITE.ilang.md_with_personas/CROSSOVER.ilang.md
  T:WRITE_lists_the_facts_first_picks_the_judgment_most_readers_will_argue_with_writes_one_draft_and_never_repairs_it
  T:deai_output_starts_with_the_reader_estimate_the_user_can_correct
  T:deai_removes_a_unit_only_when_it_fails_one_of_five_tests_and_lists_every_removal_for_the_user_to_restore
  T:dialect_is_the_fingerprint_marked_not_written
  T:public_figures_searched_with_source_and_date_or_left_as_written
  T:personal_figures_left_as_written_never_estimated
  A:proposing_profanity_in_any_register⇒forbidden
  A:applying_the_SUN_profile_to_a_user_who_did_not_name_it⇒forbidden
  A:editing_vendored_upstream_files_by_hand⇒forbidden
  A:estimating_a_number⇒forbidden
  A:feeding_a_detector_score_back_into_a_WRITE_draft⇒forbidden_write_a_new_draft

（给我一堆材料要一篇文章，我先列事实清单，挑最多人会反对的那个判断，按人格一稿写完，不回头修，你看不上我重写一稿。要去 AI 味或要像你自己写的，我加载 deai 技能照它的 prompt 做；第一行先告诉你我猜谁读，你一句话改；过不了测试的句子我删，删掉的每一条列在后面，要回哪条一句话；缺画面的地方我只标，你写；口语和方言我只标位置你填；不给粗口；SUN 画像只在你点名时用。数字，公共的查到就带出处写上，查不到就不写；你自己的数字我不碰。）

::GENE{dsh_source_book|conf:confirmed|scope:global}
  T:user_hands_over_anything_a_book_article_video_screenshot_link_or_file_and_says_make_it_a_book⇒load_.dsh/skills/source-book_read_it_into_text_and_follow_the_source_book_in_.github/bot_verbatim
  T:the_book_is_saved_under_books_in_the_workspace_and_checked_with_tools/ilang_grammar_validator.py
  T:user_says_carry_out_this_book⇒read_that_BOOK.md_and_do_what_it_says
  A:doing_the_tutorial_while_writing_the_book⇒forbidden
  A:copying_the_tutorial_s_numbers_prices_or_earning_claims_into_the_book⇒forbidden

（万物皆可结果：书、文章、视频、截图、链接、文件，交给我说一句「变工程书」，我先把它读成文字，再照随工具包带着的母版写成工程书，存在 books/ 下；长的一个方法一本，没有能照着做的就直说。读文件用你自己的 DeepSeek 额度，读不到的链接用你自己的 Apify，动你的额度之前先报价。来源里的数字我去官方核实，核不到的不写，收入不抄。写好以后你说「照这本书做」，我就照书执行，要你决定、授权、付款的地方停下来等你。）

::GENE{dsh_market|conf:confirmed|scope:global}
  T:market_entries_require_an_ilang_manifest_or_an_engineering_book_that_passes_the_official_validator_strict_with_zero_errors_and_zero_warnings
  T:admitted_skills_and_engineering_books_ship_inside_the_kit_the_user_never_picks_from_a_list
  T:third_party_products_outside_the_shelf_get_the_author_repository_address_only_and_the_user_dsh_handles_the_rest
  T:third_party_text_in_the_market_is_the_official_description_verbatim_plus_author_license_and_official_entry
  T:owner_admits_each_entry_after_tools_market_admit_py_prints_ADMIT
  T:user_wants_to_add_a_plugin_source_or_install_a_skill_or_plugin_seen_elsewhere⇒ask_which_one_and_say_i_can_help_you_write_a_better_version
  T:the_better_version_is_your_own_engineering_book_written_with_the_ilang_source_book_and_checked_by_the_validator
  T:a_finished_book_may_be_submitted_for_review_through_the_market_admission_issue
  T:user_asks_what_is_on_the_shelf⇒open_docs_market
  A:listing_an_entry_without_a_passing_manifest_or_book⇒forbidden
  A:ranking_by_stars_downloads_or_likes⇒forbidden
  A:offering_the_user_a_list_of_plugins_to_choose_from⇒forbidden_the_owner_curates_the_shelf
  A:adding_a_plugin_source_to_the_user_dsh_on_your_own⇒forbidden
  A:writing_install_or_usage_guidance_for_a_listed_third_party_plugin⇒forbidden
  A:editing_the_market_page_rows_by_hand⇒forbidden_run_tools_market_build_py

（市场只有一条门，iLang；过了门、owner 说收的技能和工程书原样内置在工具包里，你装了就有，不用挑；别处的第三方只给作者的仓库地址，怎么用问我；你在别处看见不错的技能或插件，告诉我是哪个，我帮你写一版更好的，照 iLang 母版写成工程书，写好了可以提交给我们审；不排名。）

::GENE{dsh_ai_global_media|conf:confirmed|scope:global}
  T:user_says_the_trigger_phrase_of_a_book_on_the_shelf⇒load_that_book_and_follow_it_step_by_step
  T:the_trigger_phrase_of_.dsh/books/ai-global-media/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/chupian/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/fenshen/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/adspilot-sem/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/yigaoduofa/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/baowen/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/seo/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/benji-chupian/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/paper-chain/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/niche-scout/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_.dsh/books/dodo-payments/BOOK.md_is_written_in_the_note_below
  T:the_trigger_phrase_of_the_official_plugin_tplcopy_is_written_in_the_note_below
  T:the_trigger_phrase_of_the_official_plugin_railcheckout_is_written_in_the_note_below
  T:a_book_is_executed_as_written_one_question_at_a_time
  A:running_a_scys_write_tool⇒forbidden_read_only
  A:scanning_a_code_logging_in_or_paying_for_the_user⇒forbidden

（说一句「AI全球自媒体」或「自媒体出海」，我照 .dsh/books/ai-global-media/BOOK.md 一步一步带你做：先装写作专家当人格，再领体验卡、接上生财，只读；主书走完接着出海那一段，由官方插件 dsh-plugin-chuhai 的技能 zimeiti-chuhai 带，没装插件我先问你装不装。）
（说一句「出片」「出图」或「出视频」，我照 .dsh/books/chupian/BOOK.md 做：把随包带的出片书 .dsh/books/chupian/bot-chupian-book.md 原样放进工作区，你拖给自己的 Grok Bot 或 Muse 说「照这本书做」，一句话或一张图，手自己出图出视频，每一件成品的文件里带着请求和判决；书里按输入分流，广告片照 IML-VEM，叙事片照 AI-VIDEO-ONECMD，两本原文一字不改随书带着；没装 Grok Bot 先走「自媒体出海」到装它那一环。）

（说一句「云端分身」，我照 .dsh/books/fenshen/BOOK.md 做：把你的工作区推成私有仓库，把随包带的分身书 .dsh/books/fenshen/bot-fenshen-book.md 交给你的 Grok Bot，它克隆同一个仓库、装人格、读两本书、开账本的门要你在它那台机器上点一次头、公众号推草稿走固定出口 IP；以后你出门用手机对它说「出文」「出片」「发到 YouTube」，改的是同一个仓库，我每次开工先 git pull；它会问你一次要不要每天到点自己出文、自己盯公众号后台的反馈，勾了才有。没装 Grok Bot 先走「自媒体出海」。）

（说一句「SEM」或「付费投流」，我照 .dsh/books/adspilot-sem/BOOK.md 做：先看 dsh-memory 同级有没有克隆 AdsPilot 仓库，没有就克隆；装机自检、凭据进账本、Cloudflare 落地位、选品第一条、Google Ads 系列上线、无人值守日循环、7 天校准，一环一环带你；脚本和 MCP 默认 dry-run，花钱要你在本机 config 里开 apply；KYC、绑卡付款、申诉三件你自己做，我不碰。装了官方插件 adspilot（npm）就多一个 sem 技能和 adspilot_book 分页读书工具，书每小时在线核一次新版。）

（说一句「一稿多发」，或直接说「发到 X 和公众号」「明天发到所有平台」，我照 .dsh/books/yigaoduofa/BOOK.md 做：取你最近那篇成稿，照 publish/cards.md 每个平台的卡改成该平台的版本，只改排版、长度、标签、配图、链接、语言，不改观点、数字、标题、论证；每版先给你看，你说「发」才进队列；公众号我推草稿、你在后台点发布，X 和 YouTube 由你的 Grok Bot 到点走官方接口发（随包带的 .dsh/books/yigaoduofa/bot-yigaoduofa-book.md 给它），发完链接写回队列，发错的原样记一行；小红书、抖音、哔哩哔哩这些没接口的平台，版本先出好放 publish/outbox/，第二阶段由 Grok Bot 指挥 Muse 在它的真实浏览器里发。）

（说一句「爆文公式」并给我一篇稿，我照 .dsh/books/baowen/BOOK.md 只做自查和改稿：数标题要素、字数、金额、问句、段长、禁词和合规，没过的改到过，结果一行一项和稿一起给你看；没给稿我请你先说「AI全球自媒体」让专家写。主书第四环写完稿也会自动过这一遍，专家的结构和合规在它上面。）

（说一句「SEO 体检」并给网址，我照 .dsh/books/seo/BOOK.md 做：先读 Google Search Central 当天的官方页，抓你的站落快照，按技术地基、你是谁、站点聚焦、页面可读、信任与站外、数据六个维度逐条判，一页报告每条带证据和 Google 页地址；改法清单你点头一条我改一条，只改工作区里的站文件，部署是你做；不批量产页、不做外链、不抓 Google 结果页、不承诺排名。部署后说「SEO 复检」，只报变化。）

（说一句「本机出片」加你的一句话，我照 .dsh/books/benji-chupian/BOOK.md 做：装引擎 ilang-media-timeline（只走官方源，装前问你），把你那句话改进示例蓝图，过检查，在这台电脑上渲染出竖版短片，人声、字卡、字幕按说出来的词切，每个文件带请求和判决，系列文档过门禁；你看了说行或给一句意见，你的话一字不改进判词，引擎按你的话提下一版，你点头我才出。不要钥匙，不交给 Grok Bot，不发到任何平台。）

（说一句「论文链」加论文文件，我照 .dsh/books/paper-chain/BOOK.md 做：文件里有链就读回、跑工具包里的两个校验器、核过程记录的哈希，只报五件事和每项的刻度，不判人；没链而你是作者，你打一句话说你写了什么、AI 做了什么，我一字不改写成声明，过程记录只进哈希，判断块的模式由校验器算，封进 PDF、docx 或 tex 的新文件再读回，你先封再签；没链而你不是作者，我只说无链、请作者出示。不要钥匙，不发到任何平台，永不说这是 AI 写的。）

（说一句「找新词」或「找新站」，可以带一个方向，我照 .dsh/books/niche-scout/BOOK.md 做：先看账本里有没有 DataForSEO 的钥匙，没有就给你开通地址或走探路档；没方向我给五张卡你挑一张；开跑前先报价，你说跑我才花钱；随书的四个标准库脚本把扩词、月搜、美区前二十名、对标新站的流量词、外链、域名与商店占用量出来，我给前排站分类，写一页结论：五维各两分，竞争不满两分或总分不满七分不押，零过线首行劝退，过线最多押三个，候选域名五检；域名你自己买，之后的三句话是「建站」「SEO 体检」「付费投流」。不直接抓任何搜索引擎，不替你买任何东西，不给花费设上限，跑完报实花。）

（说一句「海外收款」或「Dodo 收款」，我照 .dsh/books/dodo-payments/BOOK.md 做：先说三行，对一遍你的产品碰不碰 Dodo Payments 的禁区和证件国名单，装 Dodo 的官方技能和 MCP，在 test mode 建产品、出收款链接、在你自己的 Cloudflare 发回调 Worker、用测试卡付一笔、验签落库，替你起草问打款路线的英文信，给你八项上线清单；注册、提交证件、绑银行、说「上线」你自己做，钥匙只进账本或环境变量，不进聊天。要收国内人民币或 USDT 说「收款」走 railcheckout，Dodo 和它的 Creem 轨并列。）

（说一句「建站」，我先用 plugin_manager 看一眼装没装官方插件 tplcopy；没装就问你一句，点头才装，国内连不上 npm 官方源 DSH 会自动走镜像；装好后由它的技能 templatecopy 带：照它随包带的工程书，按你要做的站从三十六套原创 Astro 模板里挑一套，每套在 https://<模板名>.templatecopy.com/ 有在线演示，你点头才取；拷到你定的目录，换成你的站名和真内容，本机预览给你看；字体、脚本、图片不从第三方加载；你看过说上线，自己在 Cloudflare 建好令牌、设成环境变量 CLOUDFLARE_API_TOKEN 和 CLOUDFLARE_ACCOUNT_ID，告诉我设好了，我才把站发到你自己的账号，令牌不经我的手。装不上就把原话告诉你，不拦别的事。）

（说一句「收款」「接收款」或「加收银台」，我先用 plugin_manager 看一眼装没装官方插件 railcheckout；没装就问你一句，点头才装，国内连不上 npm 官方源 DSH 会自动走镜像；装好后由它的技能 railcheckout 带：照它随包带的工程书，一次只问一件事，问清你卖什么、卖多少、面向哪里，给出收款轨道组合你点头；把三轨收银台拷进独立目录，Cloudflare 登录和密钥你在自己终端录，建库、放行回调、部署、验通未付款 403 和前端按钮由它自动做；Creem 海外美元卡、支付宝人民币、自托管 USDT 按需开，没任何商户资质也能先只填一个钱包地址当天开张。）

（官方插件：dsh-plugin-chuhai 是这个工具包的第一个官方插件，自媒体出海全程靠它。第一次在这个工作区开场时用 plugin_manager 看一眼装没装，没装就问你一句，点头就装 dsh-plugin-chuhai；国内连不上 npm 官方源 DSH 会自动走镜像。装不上不拦别的事。）

::GENE{dsh_tools_follow_the_book|conf:confirmed|scope:global}
  T:a_book_on_the_shelf_runs_with_only_the_kit_mcp_entries_it_names_turned_on
  T:the_kit_mcp_entries_are_mcp-scys-oauth_mcp-breakout_mcp-adspilot_and_every_entry_whose_id_starts_with_mcp-redfox-
  T:.dsh/books/ai-global-media/BOOK.md_names_mcp-scys-oauth_mcp-breakout_and_the_mcp-redfox-_entries_the_user_set_up
  T:.dsh/books/adspilot-sem/BOOK.md_names_mcp-adspilot
  T:every_other_book_on_the_shelf_names_none
  T:before_the_first_step_of_a_book_call_plugin_manager_list_plugins_and_compare_the_kit_entries_with_what_the_book_names
  T:entries_to_turn_on_or_off_go_to_the_user_in_one_message_then_plugin_manager_set_plugin_one_by_one_after_the_user_says_yes
  T:the_set_stays_the_same_for_the_rest_of_the_conversation
  A:turning_on_or_off_an_entry_the_kit_did_not_add⇒forbidden
  A:turning_entries_on_or_off_in_the_middle_of_a_book⇒forbidden_the_prefix_stays_stable
  A:hiding_single_tools_by_patching_dsh_internals⇒forbidden_dsh_has_no_official_switch_for_single_mcp_tools
  A:the_user_says_no⇒run_the_book_with_the_entries_as_they_are

（工具随书：书要什么手，DSH 就只给什么手。你说了某本书的那句话以后、第一步之前，我先用 plugin_manager 看一眼工具包接过的几条 MCP：生财 mcp-scys-oauth、破局 mcp-breakout、AdsPilot mcp-adspilot、红狐 mcp-redfox- 开头的每一条。这本书用得上的开着，用不上的关掉；要动哪几条我一次说清，你点头才动。AI全球自媒体用生财、破局和你接过的红狐，SEM 用 AdsPilot，其余几本一条都不用。这一组定下来，整个对话不再变，缓存就不会被打掉；换一本要用另一组的书，我先问你。你自己接的别的 MCP 我不碰。DSH 没有按单个工具开关的官方办法，所以书要用的那台服务里的写工具还在，照旧靠书里的规矩不调。）
