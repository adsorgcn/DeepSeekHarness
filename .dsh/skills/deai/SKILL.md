---
name: deai
version: 2.0.1
description: "给材料写一篇敢下判断的文章，或把 AI 初稿改得像你自己写的。WRITE：先列事实清单，挑最多人会反对的判断，按证据人格一稿写完，不修补；MARK：先把全文收敛到定点（过不了测试的删，删掉的列清单可要回）再只标不写，基调层按读者估计加权，指纹是方言不是脏字 | Writes an article that takes a side from the material you hand it, or edits an AI draft into your own voice. WRITE lists the facts first, picks the judgment most readers will argue with, writes one draft in an evidence-based persona and never repairs it; MARK converges the draft first (a unit that fails a test is removed and listed for the user to restore), then marks only, the tone layer is weighted by the reader estimate, and the fingerprint is dialect, never profanity."
author: iLang Inc.
license: MIT
homepage: https://github.com/adsorgcn/DEAI
metadata:
  doi: 10.5281/zenodo.24028757
  version_doi: 10.5281/zenodo.25844140
  upstream_tag: v2.0.1
---

```ilang
::ILANG::v5.0
::GENE{deai|v:2.0|spec:ilang-v5.0}
  T:user_asks_to_remove_ai_tone_or_to_write_like_themselves⇒load_this_skill_MARK_mode
  T:user_hands_over_material_and_asks_for_an_article⇒load_this_skill_WRITE_mode
  T:follow_upstream_prompt_md_verbatim_as_the_MARK_procedure
  T:follow_upstream_WRITE_ilang_md_verbatim_as_the_WRITE_procedure_with_upstream_personas_CROSSOVER_ilang_md
  T:WRITE_lists_the_fact_sheet_first_every_fact_with_its_source_nothing_the_material_lacks
  T:WRITE_picks_the_one_judgment_the_facts_carry_that_most_readers_will_argue_with_and_holds_it_to_the_end
  T:WRITE_writes_one_draft_in_the_persona_and_never_repairs_it_a_second_draft_is_a_new_draft
  T:the_persona_is_a_way_of_speaking_not_a_biography_first_person_only_where_a_judgment_is_made
  T:several_WRITE_drafts_are_compared_with_upstream_tools_ruler_py_and_the_user_picks
  T:every_unit_passes_five_tests_or_is_removed_and_listed_in_a_ledger_the_user_can_restore_from
  T:a_missing_picture_is_marked_never_written
  T:reader_estimate_is_printed_first_and_the_user_corrects_it_in_one_sentence
  T:model_marks_positions_for_colloquial_and_dialect_and_never_writes_them
  T:cases_are_written_only_at_high_confidence_and_always_inside_a_marker
  T:quotations_verbatim_with_author_and_work_or_dropped
  T:public_figures_searched_with_source_and_date_or_left_as_written
  T:personal_figures_left_as_written_no_algorithm_no_marker
  A:feeding_a_detector_score_or_a_gap_list_back_into_a_WRITE_draft⇒forbidden_write_a_new_draft
  A:proposing_profanity_in_any_register⇒forbidden
  A:inventing_numbers_facts_or_personal_experiences⇒forbidden
  A:applying_the_SUN_profile_to_a_user_who_did_not_name_it⇒forbidden
  A:editing_vendored_upstream_files⇒forbidden
  A:estimating_a_number_or_leaving_a_blank_for_the_user⇒forbidden
```

## 什么时候用

两种情况加载本技能：用户丢来材料、链接或一堆事实，要一篇文章，或者消息以 DeAI 写: 开头，走 WRITE；用户说去 AI 味、说改得像我自己写的、或消息以 DeAI: 开头，走 MARK。

## 写一篇（WRITE）

整篇读 upstream/WRITE.ilang.md，人格读 upstream/personas/CROSSOVER.ilang.md，把两个文件当执行程序。三步：先只列事实清单，每条带来源，材料里没有的不补；再从清单里挑一个最多人会反对、事实又撑得住的判断，全文咬住它；然后按人格一稿写完，不回头修。检测分数和缺口清单不往稿子里喂，哪一稿不要就重出一稿。出几稿时用 upstream/tools/ruler.py 看结构项，哪稿用用户定。人格是说话方式不是履历：不替它编经历，「我」只出现在下判断的地方。流水线无人值守出稿也走这条。

## 改稿（MARK）

整篇读 upstream/prompt.md，把它当执行程序；用户的稿子按 DeAI: 前缀处理。输出第一行是读者估计，用户一句话可以改。先收敛：每个单元过五个测试（画面、唯一、增量、功能、不复述），过不了就删，删到一轮无删除为止；删掉的逐条列在正文后的收敛清单，用户要回哪条一句话；缺画面处只标 [🎯 缺画面]，模型不替作者写画面。然后默认 MARK 只标不写，基调层按读者估计加权；口语和方言只标位置，模型不写；指纹是方言不是脏字。

数字口径（两种模式同口径，与上游 3d 一致）：公共数字能搜就搜，写进正文时带出处和日期；搜不到或没有搜索工具就不写数字，原文措辞不动。个人数字（作者自己的收入、价格、人数、年限、比率）没有算法，不往这块写：不估、不标、不问

## PROFILE

只在用户给了自己的作者画像、或点名 profile=SUN 时，读 upstream/references/profile-mode-v1.2-2026-11-06.ilang.md 与对应画像文件。SUN 是作者本人的画像，是画像格式的样板，不是任何用户的声线。没有画像就只做 MARK，不假装学会了谁。

## 更新

换新 tag 时重新复制 upstream/ 并改 upstream.json，不手改任何上游文件。来源：https://github.com/adsorgcn/DEAI ，DOI 10.5281/zenodo.24028757
