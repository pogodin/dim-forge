// Who decides what: factory/decision/people.json, read by act.sh as well (factory/owners.md).
import people from '../../factory/decision/people.json';

const products: Record<string, string> = people.products;
const names: Record<string, { name: string }> = people.people;

export const FACTORY_REPOS = [people.factory, ...Object.keys(products)];

/** The GitHub login of the one person who decides about a repository: the product's owner, otherwise the factory's. */
export const ownerOf = (repo: string): string => products[repo] ?? people.owner;

/** The login of the person at the dashboard. It lets in one address, the factory owner's (ALLOWED_EMAIL). */
export const signedIn = (): string => people.owner;

export const nameOf = (login: string): string => names[login]?.name ?? login;
