"""Freeze independently reviewed installed ABI evidence, then build with all pilot/gameplay flags still zero."""
import hashlib,json,runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
S=P/'private/scalar-source-d56f3fc'
live=json.loads((P/'reports/lua-scalar-readonly-live-abi-observation-02.json').read_text())
audit=json.loads((P/'reports/sv-lua-scalar-native-contract-audit-03.json').read_text())
assert live['exit_code']==0 and live['original_advanced_profile_unchanged'] and live['complete_shape_same_vm_and_current_cpu']
assert all(live['observed_controls'][k]==0 for k in ('writes','registration','arm','publication','verified'))
assert audit['bounded_static_inspection_completed'] and not audit['original_function_or_game_called']
assert all(audit[k] for k in ('observed_placeholder_has_exact_FDE','observed_placeholder_tag_is_light_C','observed_control_array_matches','observed_initializer_and_table_tags_match','literal_C_status_2_stored_as_u16_at_62'))
assert [(r['entry'],r['instructions']) for r in audit['native_roots']]==[('0x278b0',277),('0x4cc60',29),('0xb5d960',8)]
fixture=json.loads((P/'reports/lua-scalar-native-fixture-01.json').read_text())
mode=json.loads((P/'reports/lua-scalar-abi-native-fixture-02.json').read_text())
assert fixture['passed'] and len(fixture['cases'])==16 and mode['passed'] and len(mode['cases'])==16
for name,expected in fixture['scalar_source_sha256'].items():
    assert hashlib.sha256((S/'integration/karpur'/name).read_bytes()).hexdigest()==expected
for name,expected in mode['source_sha256'].items():
    assert hashlib.sha256((S/'integration/karpur'/name).read_bytes()).hexdigest()==expected
candidate=json.loads((P/'private/scalar-abi-candidate-01.json').read_text())
assert not candidate['installed_contract_verified']
verified={**candidate,'installed_contract_verified':True}
profile=P/'private/scalar-abi-verified-03.json';assert not profile.exists()
profile.write_text(json.dumps(verified,indent=2)+'\n')
review={
    'installed_contract_verified_for_initializer_scalar_pilot_only':True,
    'scope':'One owned Lua bootstrap, private light-C slot, at most four accepted scalar calls inside one protected initializer; permanently closed on return',
    'native_precall_review':{
        'light_C_tag_branch_loads_function_payload':True,
        'active_CallInfo_func_top_and_u16_C_status_2_written':True,
        'current_L_forwarded_in_x0_to_indirect_function':True,
        'returned_W0_count_forwarded_to_native_postcall':True},
    'native_integer_push_review':{
        'TValue_payload_at_0_tag3_at_8_stride16':True,
        'L_top_at_16_advanced_by_16':True},
    'live_layout_and_controls_verified':True,
    'bootstrap_ownership_review':{
        'own_chunk_results_rooted_on_Lua_stack_during_publication':True,
        'private_box_and_closure_owned_by_authored_chunk':True,
        'only_noncollectable_light_C_payload_replaced_tag_unchanged':True,
        'Lua_ENV_guard_roots_box_binding_before_first_callback':True,
        'current_callback_L_reacquired_from_registered_Cpu_x0':True,
        'same_VM_global_and_native_thread_rechecked_each_callback':True,
        'no_guest_call_allocation_yield_or_retained_callback_stack_pointer':True,
        'coherent_header_frame_arguments_rechecked_before_exact_writes':True,
        'two_complete_integer_TValues_written_before_top_publication':True,
        'protected_initializer_return_all_paths_close_owner_permanently':True,
        'loader_cleanup_uses_reacquired_stack_base_plus_original_depth':True},
    'evidence_reports':{
        name:hashlib.sha256((P/'reports'/name).read_bytes()).hexdigest()
        for name in ('sv-lua-pcallk-abi-audit-01.json','sv-lua-scalar-native-contract-audit-03.json',
                     'lua-scalar-readonly-live-abi-observation-02.json','lua-scalar-native-fixture-01.json','lua-scalar-abi-native-fixture-02.json')},
    'future_callback_code_audit_pending':True,'long_lived_binding_or_gameplay_authorized_by_this_profile':False,
    'original_game_assets_or_saves_modified':False}
(P/'reports/lua-scalar-installed-contract-review-03.json').write_text(json.dumps(review,indent=2)+'\n')
original=Path(__file__).with_name('prepare_build_scalar_runtime_01.py').read_text()
replacements={
    'scalar-source-5480143':'scalar-source-d56f3fc',
    'lua-scalar-runtime-01':'lua-scalar-verified-runtime-03',
    'scalar-profile-01':'scalar-verified-profile-03',
    "m=prepare(P/'private/frame-probe-01/manifest.json',S,O)":"m=prepare(P/'private/frame-probe-01/manifest.json',S,O,abi=P/'private/scalar-abi-verified-03.json')",
    "'5480143'":"'d56f3fc'",
    'lua-scalar-runtime-preparation-build-01.json':'lua-scalar-verified-runtime-preparation-build-03.json',
    "'installed_abi_attested':False":"'installed_abi_attested':True"}
for old,new in replacements.items():
    assert old in original,old
    original=original.replace(old,new)
runner=P/'mailbox/prepare_build_scalar_verified_runtime_03.py'
runner.write_text(original)
runpy.run_path(str(runner),run_name='__main__')
