-- Review + run in Supabase SQL Editor (owner). Not applied by the agent.
-- 1) Audit: every policy and table grant for the 4 fleet tables.
select tablename, policyname, roles, cmd, qual, with_check from pg_policies where schemaname='public' order by 1,2;
select table_name, grantee, string_agg(privilege_type, ',' order by privilege_type) from information_schema.role_table_grants
 where table_schema='public' and table_name in ('boards','incident_reports','decisions','board_health') and grantee in ('anon','authenticated') group by 1,2 order by 1,2;
select p.proname, p.prosecdef from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public';  -- exposed RPCs

-- 2) Least privilege: Supabase default grants ALL to anon/authenticated; RLS is then the only guard. Tighten grants too.
revoke all on public.boards, public.incident_reports, public.decisions, public.board_health from anon, authenticated;
grant insert on public.boards, public.incident_reports, public.decisions, public.board_health to anon;   -- boards append only
grant select on public.boards, public.incident_reports, public.decisions, public.board_health to authenticated;  -- fleet read only

-- 3) Demo account (public creds) must not change its password/email. GoTrue has no per-user switch, so block it in the DB.
create or replace function public.block_demo_credential_change() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if coalesce((old.raw_app_meta_data->>'demo')::boolean, false)
     and (new.encrypted_password is distinct from old.encrypted_password or new.email is distinct from old.email)
     and current_user <> 'postgres' then   -- GoTrue runs as supabase_auth_admin (user AND admin API); SQL editor = postgres
    raise exception 'demo account is read-only';
  end if;
  return new;
end $$;
drop trigger if exists block_demo_credential_change on auth.users;
create trigger block_demo_credential_change before update on auth.users for each row execute function public.block_demo_credential_change();
-- To reset the demo password later: run create_demo_user.py after `alter table auth.users disable trigger block_demo_credential_change;` then re-enable.
-- 4) Dashboard: Authentication -> Sign In / Providers -> turn OFF "Allow new users to sign up" (signup is currently ON:
--    anyone who confirms an email gets read access to every report). Also enable "Secure password change".
