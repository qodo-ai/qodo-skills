"""Discover all maintained behavior tests; explicitly account for restricted-worker exclusions."""
import argparse
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
SOCKET_CASES = (
    'tests.test_product_handoffs.ProductHandoffTests.test_refresh_request_retains_activity_until_worker_has_its_own_lease',
    'tests.test_cockpit.StoryTests.test_media_route_serves_only_session_media',
    'tests.test_cockpit.StyleTests.test_refresh_from_the_page_runs_in_the_background',
    'tests.test_cockpit.StyleTests.test_reveal_opens_only_the_session_folder',
    'tests.test_cockpit.StyleTests.test_manage_work_packages',
    'tests.test_cockpit.StyleTests.test_app_state_shared_by_every_session',
    'tests.test_cockpit.StyleTests.test_server_routes',
    'tests.test_cockpit.RecipeTests.test_served_page_saves_recipes_and_sends_requests',
    'tests.test_product_session_http.ProductSessionHTTPTests.test_multi_session_notes_and_publish_preserve_explicit_server_boundary',
    'tests.test_product_session_http.ProductSessionHTTPTests.test_product_get_origin_guard_precedes_payload_and_resource_routes',
    'tests.test_product_access_activity.ProductAccessActivityTests.test_originless_requests_need_browser_admission_before_data_or_ask',
    'tests.test_product_access_activity.ProductAccessActivityTests.test_browser_bootstrap_cookie_and_restart_invalidation',
    'tests.test_product_access_activity.ProductAccessActivityTests.test_browser_asset_requests_can_run_concurrently',
    'tests.test_product_access_activity.ProductAccessActivityTests.test_real_serve_delivers_access_only_to_browser_not_console',
    'tests.test_product_access_activity.ProductAccessActivityTests.test_trash_refuses_another_tab_inflight_note_then_preserves_it_in_recoverable_trash',
    'tests.test_product_access_activity.ProductAccessActivityTests.test_trash_refuses_cross_process_refresh_writer',
    'tests.test_product_review_hardening.ProductReviewHardeningTests.test_body_limit_precedes_read_and_event_offsets_have_typed_errors',
)
GIT_CASES = (
    'tests.test_cockpit.FormatTests.test_memory_gets_its_own_repo_outside_any',
    'tests.test_cockpit.FormatTests.test_memory_commits_in_each_repo_and_never_inits_a_broad_folder',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_feature_branch_is_collected_then_its_diff_commits_and_local_state_are_read',
    'tests.test_branch_scope.BranchScopeTests.test_when_the_branch_has_no_work_of_its_own_then_it_is_refused',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_remote_url_is_read_then_any_provider_path_is_kept',
    'tests.test_branch_scope.BranchScopeTests.test_when_new_local_commits_land_then_live_state_says_how_many',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_local_review_ran_then_it_is_the_branch_findings',
    'tests.test_branch_scope.BranchScopeTests.test_when_the_same_branch_is_asked_for_again_then_its_package_is_reused',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_pr_opens_for_the_branch_then_the_package_continues_as_that_pr_under_the_same_key',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_branch_is_shown_then_the_page_gets_its_branch_fields_and_parts',
    'tests.test_branch_scope.BranchScopeTests.test_when_the_reviewer_runs_local_reviews_then_the_page_only_says_they_are_queued_for_the_agent',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_local_review_fails_then_its_reason_is_kept_for_the_page',
    'tests.test_branch_scope.BranchScopeTests.test_when_a_branch_has_no_local_review_then_finding_review_is_an_empty_state_not_an_error',
    'tests.test_branch_scope.BranchScopeTests.test_when_triage_files_are_named_for_a_branch_then_gaps_the_check_and_walkthrough_agree',
    'tests.test_offer_hook.OfferHookTests.test_when_the_pr_only_changes_docs_then_nothing_is_added',
    'tests.test_offer_hook.OfferHookTests.test_when_a_script_pushes_to_an_open_pr_then_the_offer_context_is_added_once',
    'tests.test_offer_hook.OfferHookTests.test_when_a_branch_without_upstream_is_pushed_to_its_pr_then_the_offer_context_is_added',
    'tests.test_offer_hook.OfferHookTests.test_when_the_default_branch_is_master_then_a_docs_only_pr_is_still_skipped',
    'tests.test_offer_hook.OfferHookTests.test_when_git_c_names_a_quoted_folder_with_spaces_then_its_push_counts',
    'tests.test_offer_hook.OfferHookTests.test_when_a_new_docs_branch_is_pushed_and_its_pr_opened_then_nothing_is_added',
    'tests.test_offer_hook.OfferHookTests.test_when_the_push_happened_before_the_turn_began_then_nothing_is_added',
    'tests.test_offer_hook.OfferHookTests.test_when_a_push_prints_its_existing_pr_link_then_the_push_still_counts',
    'tests.test_offer_hook.OfferHookTests.test_when_a_command_pushes_after_changing_directory_then_that_checkout_is_checked',
    'tests.test_offer_hook.OfferHookTests.test_when_a_gh_write_follows_a_push_it_did_not_make_then_nothing_is_added',
)


def cases(suite):
    for entry in suite:
        if isinstance(entry, unittest.TestSuite):
            yield from cases(entry)
        else:
            yield entry


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.blocked = []

    def addError(self, test, err):
        message = str(err[1])
        if isinstance(err[1], PermissionError) or 'Agent Session Review suite ' in message:
            self.blocked.append({'id': test.id(), 'reason': message})
        super().addError(test, err)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--offline', action='store_true', help='Account for known denied socket/Git cases without attempting them')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    discovered = list(cases(unittest.defaultTestLoader.discover(str(ROOT / 'tests'), top_level_dir=str(ROOT))))
    ids = [test.id() for test in discovered]
    if len(ids) != len(set(ids)):
        raise RuntimeError('Duplicate maintained test identities')
    excluded = []
    restricted = set(SOCKET_CASES + GIT_CASES) if args.offline else set()
    if args.offline:
        missing = restricted - set(ids)
        if missing:
            raise RuntimeError('Offline accounting references missing tests: ' + ', '.join(sorted(missing)))
        excluded = [{'id': test.id(), 'reason': 'prior denied socket path' if test.id() in SOCKET_CASES
                     else 'parent-owned real Git fixture path'} for test in discovered if test.id() in restricted]
    selected = [test for test in discovered if test.id() not in restricted]
    report = {'discovered': len(discovered), 'selected': len(selected), 'excluded': excluded,
              'mode': 'offline' if args.offline else 'full', 'ids': ids}
    for item in excluded:
        print('NOT RUN (parent full suite): ' + item['id'] + ' — ' + item['reason'], flush=True)
    if not args.list:
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(unittest.TestSuite(selected))
        report.update(testsRun=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                      skipped=len(result.skipped), blocked=result.blocked, successful=result.wasSuccessful())
    else:
        print(json.dumps(report, indent=2))
    Path(os.environ['COCKPIT_TEST_SUMMARY']).write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return 0 if args.list or report['successful'] else 1


if __name__ == '__main__':
    sys.exit(main())
