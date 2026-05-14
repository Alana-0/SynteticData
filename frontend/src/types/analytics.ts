export type Summary = {
  schemas: number;
  tables_analyzed: number;
  columns_analyzed: number;
  synthetic_tables: number;
  synthetic_rows: number;
  tables_validated: number;
  numeric_metrics: number;
  mining_transactions: number;
  association_rules: number;
  public_states: number;
  public_municipalities: number;
  quality_score: number;
  referential_integrity_issues: number;
};

export type CountPoint = {
  label?: string;
  range?: string;
  period?: string;
  count: number;
  table_name?: string;
  column_name?: string;
};

export type SyntheticVsPublic = {
  table_name: string;
  real_count: number;
  synthetic_count: number;
  percentage_difference?: number;
  coherence?: string;
};

export type Rule = {
  antecedents?: string;
  consequents?: string;
  support?: number;
  confidence?: number;
  lift?: number;
};

export type Paged<T> = {
  items: T[];
  page: number;
  page_size: number;
  total: number;
};
