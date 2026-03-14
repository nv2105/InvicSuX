export type NavItem = {
  label: string;
  route?: string;
  icon: string;
  permissions?: string[];
  children?: NavItem[];
};
