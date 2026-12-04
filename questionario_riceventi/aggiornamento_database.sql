-- Per una tabella risposte già esistente. Conserva le risposte precedenti.
alter table public.risposte
add column if not exists artefatto text
check (artefatto in ('A', 'B', 'C'));
