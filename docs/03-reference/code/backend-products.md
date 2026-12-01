# Code reference (backend): products

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/products/linking.py`

Product master merge (SAP COMMPR01): every product reference points at the

- class `Matcher()`: Exact lookup over the product master (loaded once).
  - `load(cls, db_or_conn)`
  - `match(self, text: str \| None, model: str \| None=None)`
- `match_crm_product(m: Matcher, name, model)`: 
- _5 private name(s) not listed_

### `app/modules/products/models/application.py`

- class `ProductApplication(Base, TimestampMixin)`: Where/what a finished product is used for (e.g. "OHE inspection",

### `app/modules/products/models/price_condition.py`

Pricing conditions (SAP VK11–VK13), kept deliberately simple — no

- class `ProductPriceCondition(Base, TimestampMixin)`: 

### `app/modules/products/models/product.py`

- class `FinishedProduct(Base, TimestampMixin)`: Finished product the company manufactures and sells (e.g. RRB Sanding
- class `ProductSpecification(Base)`: One technical parameter of a product (e.g. Max speed on rail = 40 km/h).

### `app/modules/products/numbering.py`

Product codes: one running number per product type — 01, 02 … 99, 100 …

- `series_key(product_type: str)`: 
- `preview_code(db: Session, product_type: str)`: The code the next product of this type would get (not reserved).
- `next_code(db: Session, product_type: str)`: Take the next number of this type. Advisory lock + row lock, so two saves never draw the same numbe…
- _1 private name(s) not listed_

### `app/modules/products/pricing.py`

Price determination from the pricing conditions (SAP VK11 records, read the

- `resolve(db: Session, *, product_id: int \| None=None, store_item_id: int \| None=None, service_code: str \| N…`: 
- `freight_amount(resolved: dict, order_value: float)`: 
- `override_problem(resolved: dict, *, unit_price: float, discount_percent: float, label: str)`: Why a typed price / discount differs from the conditions, or None.
- `below_min(resolved: dict, *, unit_price: float, discount_percent: float)`: 
- `validate(db: Session, data: dict, *, exclude_id: int \| None=None)`: Normalises and checks one record (dict of model fields). Raises 422 /
- `check_overlap(db: Session, data: dict, *, exclude_id: int \| None=None)`: 
- _4 private name(s) not listed_

### `app/modules/products/routes/applications.py`

Product applications master. Retired (is_active=false), never deleted —

- `async list_applications(include_inactive: bool=False, db: Session=Depends(get_db))`: 
- `async create_application(payload: ProductApplicationCreate, db: Session=Depends(get_db), user: User=Depends(_…`: 
- `async update_application(application_id: int, payload: ProductApplicationUpdate, db: Session=Depends(get_db),…`: 
- _3 private name(s) not listed_

### `app/modules/products/routes/price_conditions.py`

Pricing conditions (country prices inside a product) and the price lookup

- `async meta(_user: User=Depends(_CAN_VIEW))`: 
- `async lookup_items(kind: str='product', search: str='', db: Session=Depends(get_db), _user: User=Depends(_CAN…`: Pick-list for the condition form: products (master) or spares (Item
- `async convert_price(amount: float, currency: str='INR', on: date \| None=None, db: Session=Depends(get_db), _…`: A price in every active currency at Finance's exchange rate in force on the
- `async resolve_price(product_id: int \| None=None, store_item_id: int \| None=None, service_code: str \| None=…`: The price, discount and freight that apply to an item for a customer
- `async list_conditions(condition_type: str \| None=None, item_kind: str \| None=None, product_id: int \| None=…`: 
- `async create_condition(payload: ProductPriceConditionCreate, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async update_condition(cid: int, payload: ProductPriceConditionUpdate, db: Session=Depends(get_db), user: Use…`: Rate, validity and status change; the key (type, item, customer)
- `async delete_condition(cid: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: Removes a record. Lines already priced from it keep their price — the
- _5 private name(s) not listed_

### `app/modules/products/routes/products.py`

Product master: the finished products the company makes and sells, with

- `async product_meta(db: Session=Depends(get_db), user: User=Depends(require_tab_access('crm', 'products')))`: Every type / status with `allowed` = the user's roles offer it (never filtered: a saved
- `async lookup_store_items(search: str='', db: Session=Depends(get_db))`: Store items to link as a product's finished-good stock item. Lives here
- `async list_products(search: str='', product_type: str='', status: str='', application_id: int \| None=None, d…`: 
- `async create_product(payload: ProductCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_CREATE))`: 
- `async get_product(product_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('crm',…`: 
- `async update_product(product_id: int, payload: ProductUpdate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async delete_product(product_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('crm…`: 
- _7 private name(s) not listed_

### `app/modules/products/schemas/application.py`

- class `ProductApplicationCreate(BaseModel)`: 
- class `ProductApplicationUpdate(BaseModel)`: 
- class `ProductApplicationResponse(BaseModel)`: 

### `app/modules/products/schemas/price_condition.py`

- class `ProductPriceConditionCreate(BaseModel)`: 
- class `ProductPriceConditionUpdate(BaseModel)`: 
- class `ProductPriceConditionResponse(BaseModel)`: 

### `app/modules/products/schemas/product.py`

- class `ProductSpecificationPayload(BaseModel)`: 
- class `ProductSpecificationResponse(BaseModel)`: 
- class `ProductApplicationRef(BaseModel)`: 
- class `ProductCreate(BaseModel)`: 
- class `ProductUpdate(BaseModel)`: 
- class `ProductResponse(BaseModel)`: 

