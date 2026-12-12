---
name: deai
version: 1.7.0
description: "去 AI 味与按作者画像写作的技能；默认 MARK 先把全文收敛到定点（过不了测试的删，删掉的列清单可要回）再只标不写，基调层按读者估计加权，指纹是方言不是脏字 | Removes AI tone and writes in the author's own voice; MARK converges the draft first (a unit that fails a test is removed and listed for the user to restore), then marks only, the tone layer is weighted by the reader estimate, and the fingerprint is dialect, never profanity."
author: iLang Inc.
license: MIT
homepage: https://github.com/adsorgcn/DEAI
metadata:
  doi: 10.5281/zenodo.24028757
  upstream_tag: v1.7.0
---

```ilang
::ILANG::v5.0
::GENE{deai|v:1.6|spec:ilang-v5.0}
  T:user_asks_to_remove_ai_tone_or_to_write_like_themselves⇒load_this_skill
  T:follow_upstream_prompt_md_verbatim_as_the_procedure
  T:every_unit_passes_five_tests_or_is_removed_and_listed_in_a_ledger_the_user_can_restore_from
  T:a_missing_picture_is_marked_never_written
  T:reader_estimate_is_printed_first_and_the_user_corrects_it_in_one_sentence
  T:model_marks_positions_for_colloquial_and_dialect_and_never_writes_them
  T:cases_are_written_only_at_high_confidence_and_always_inside_a_marker
  T:quotations_verbatim_with_author_and_work_or_dropped
  T:public_figures_searched_with_source_and_date_or_left_as_written
  T:personal_figures_left_as_written_no_algorithm_no_marker
  A:proposing_profanity_in_any_register⇒forbidden
  A:inventing_numbers_or_personal_experiences⇒forbidden
  A:applying_the_SUN_profile_to_a_user_who_did_not_name_it⇒forbidden
  A:editing_vendored_upstream_files⇒forbidden
  A:estimating_a_number_or_leaving_a_blank_for_the_user⇒forbidden
```

## 什么时候用

用户说去 AI 味、说改得像我自己写的、或消息以 DeAI: 开头时，加载本技能。

## 怎么用

整篇读 upstream/prompt.md，把它当执行程序；用户的稿子按 DeAI: 前缀处理。输出第一行是读者估计，用户一句话可以改。先收敛：每个单元过五个测试（画面、唯一、增量、功能、不复述），过不了就删，删到一轮无删除为止；删掉的逐条列在正文后的收敛清单，用户要回哪条一句话；缺画面处只标 [🎯 缺画面]，模型不替作者写画面。然后默认 MARK 只标不写，基调层按读者估计加权；口语和方言只标位置，模型不写；指纹是方言不是脏字。

数字口径（与上游 3d 同口径）：公共数字能搜就搜，写进正文时带出处和日期；搜不到或没有搜索工具就不写数字，原文措辞不动。个人数字（作者自己的收入、价格、人数、年限、比率）没有算法，不往这块写：不估、不标、不问

## PROFILE

只在用户给了自己的作者画像、或点名 profile=SUN 时，读 upstream/references/profile-mode-v1.2-2026-11-06.ilang.md 与对应画像文件。SUN 是作者本人的画像，是画像格式的样板，不是任何用户的声线。没有画像就只做 MARK，不假装学会了谁。

## 更新

换新 tag 时重新复制 upstream/ 并改 upstream.json，不手改任何上游文件。来源：https://github.com/adsorgcn/DEAI ，DOI 10.5281/zenodo.24028757
