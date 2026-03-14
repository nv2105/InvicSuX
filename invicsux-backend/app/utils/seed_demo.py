from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.auth import User
from app.models.enums import ContactType, LocationType, PermissionAction, UserStatus
from app.models.inventory import (
    Contact,
    DeliveryOrder,
    InternalTransfer,
    InventoryAdjustment,
    Location,
    Product,
    ProductCategory,
    Receipt,
    UserWarehouse,
    Warehouse,
)
from app.models.rbac import Module, Page, Permission, Role, RolePermission, UserRole
from app.schemas.operations import (
    DeliveryOrderUpsertRequest,
    InventoryAdjustmentUpsertRequest,
    InternalTransferUpsertRequest,
    ReceiptUpsertRequest,
)
from app.services.adjustment_service import InventoryAdjustmentService
from app.services.delivery_service import DeliveryOrderService
from app.services.receipt_service import ReceiptService
from app.services.transfer_service import InternalTransferService

SEED_NOTES_MARKER = 'Seeded demo flow for InvicSuX local walkthrough'


@dataclass
class DemoContext:
    admin_user: User
    main_warehouse: Warehouse
    secondary_warehouse: Warehouse
    receiving_location: Location
    picking_location: Location
    production_location: Location
    secondary_location: Location
    steel_product: Product
    box_product: Product
    gloves_product: Product
    labels_product: Product
    supplier: Contact
    customer: Contact


def _seed_note(label: str) -> str:
    return f'{SEED_NOTES_MARKER} | {label}'


async def _one_by(session: AsyncSession, model: type, **filters):
    clauses = [getattr(model, key) == value for key, value in filters.items()]
    return (await session.execute(select(model).where(*clauses))).scalar_one_or_none()


async def _ensure_role_permissions(session: AsyncSession, role: Role, permissions: list[Permission]) -> None:
    existing = (await session.execute(select(RolePermission).where(RolePermission.role_id == role.id))).scalars().all()
    existing_ids = {item.permission_id for item in existing}
    target_ids = {item.id for item in permissions}
    for mapping in existing:
        if mapping.permission_id not in target_ids:
            await session.delete(mapping)
    for permission in permissions:
        if permission.id not in existing_ids:
            session.add(RolePermission(role_id=role.id, permission_id=permission.id))
    await session.flush()


async def _ensure_user_roles(session: AsyncSession, user: User, roles: list[Role]) -> None:
    existing = (await session.execute(select(UserRole).where(UserRole.user_id == user.id))).scalars().all()
    existing_ids = {item.role_id for item in existing}
    target_ids = {item.id for item in roles}
    for assignment in existing:
        if assignment.role_id not in target_ids:
            await session.delete(assignment)
    for role in roles:
        if role.id not in existing_ids:
            session.add(UserRole(user_id=user.id, role_id=role.id))
    await session.flush()


async def _ensure_user_warehouses(session: AsyncSession, user: User, warehouses: list[Warehouse], default_warehouse: Warehouse | None) -> None:
    existing = (await session.execute(select(UserWarehouse).where(UserWarehouse.user_id == user.id))).scalars().all()
    existing_map = {item.warehouse_id: item for item in existing}
    target_ids = {item.id for item in warehouses}
    for assignment in existing:
        if assignment.warehouse_id not in target_ids:
            await session.delete(assignment)
    for warehouse in warehouses:
        assignment = existing_map.get(warehouse.id)
        if assignment is None:
            assignment = UserWarehouse(user_id=user.id, warehouse_id=warehouse.id)
            session.add(assignment)
        assignment.is_default = default_warehouse is not None and warehouse.id == default_warehouse.id
    await session.flush()


async def _ensure_module(session: AsyncSession, module_name: str, icon: str, route_path: str, display_order: int) -> Module:
    module = await _one_by(session, Module, route_path=route_path)
    if module is None:
        module = Module(module_name=module_name, icon=icon, route_path=route_path, display_order=display_order, is_active=True)
        session.add(module)
        await session.flush()
    else:
        module.module_name = module_name
        module.icon = icon
        module.display_order = display_order
        module.is_active = True
    return module


async def _ensure_page(session: AsyncSession, module: Module, page_name: str, route: str, component_name: str, display_order: int) -> Page:
    page = await _one_by(session, Page, route=route)
    if page is None:
        page = Page(module_id=module.id, page_name=page_name, route=route, component_name=component_name, display_order=display_order, is_active=True)
        session.add(page)
        await session.flush()
    else:
        page.module_id = module.id
        page.page_name = page_name
        page.component_name = component_name
        page.display_order = display_order
        page.is_active = True
    return page


async def _ensure_permission(session: AsyncSession, code: str, description: str, module: Module | None, page: Page | None, action: PermissionAction) -> Permission:
    permission = await _one_by(session, Permission, permission_code=code)
    if permission is None:
        permission = Permission(
            permission_code=code,
            description=description,
            module_id=module.id if module else None,
            page_id=page.id if page else None,
            action=action,
            is_active=True,
        )
        session.add(permission)
        await session.flush()
    else:
        permission.description = description
        permission.module_id = module.id if module else None
        permission.page_id = page.id if page else None
        permission.action = action
        permission.is_active = True
    return permission


async def _ensure_user(
    session: AsyncSession,
    *,
    login_id: str,
    first_name: str,
    last_name: str,
    email: str,
    phone: str,
    password: str,
    is_superuser: bool,
) -> User:
    user = await _one_by(session, User, login_id=login_id)
    if user is None:
        user = User(
            login_id=login_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            password_hash=get_password_hash(password),
            password_last_changed=datetime.now(UTC),
            status=UserStatus.ACTIVE,
            is_superuser=is_superuser,
        )
        session.add(user)
        await session.flush()
    else:
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone = phone
        user.status = UserStatus.ACTIVE
        user.is_superuser = is_superuser
    return user


async def _ensure_reference_data(session: AsyncSession) -> DemoContext:
    async def ensure_category(code: str, name: str, description: str) -> ProductCategory:
        category = await _one_by(session, ProductCategory, code=code)
        if category is None:
            category = ProductCategory(code=code, name=name, description=description)
            session.add(category)
            await session.flush()
        else:
            category.name = name
            category.description = description
        return category

    raw_category = await ensure_category('RAW', 'Raw Materials', 'Raw materials used for inventory demo flows.')
    pkg_category = await ensure_category('PKG', 'Packaging', 'Packaging supplies used for outgoing deliveries.')
    ppe_category = await ensure_category('PPE', 'Safety Gear', 'Protective equipment kept under warehouse stock control.')

    main_warehouse = (
        await session.execute(select(Warehouse).where(or_(Warehouse.short_code == 'MAIN', Warehouse.name == 'Main Warehouse')))
    ).scalar_one_or_none()
    if main_warehouse is None:
        main_warehouse = Warehouse(
            short_code='MAIN',
            name='Main Warehouse',
            description='Primary receiving and dispatch warehouse.',
            address='12 Industrial Estate, Chennai',
        )
        session.add(main_warehouse)
        await session.flush()
    else:
        main_warehouse.short_code = 'MAIN'
        main_warehouse.name = 'Main Warehouse'
        main_warehouse.description = 'Primary receiving and dispatch warehouse.'
        main_warehouse.address = '12 Industrial Estate, Chennai'

    secondary_warehouse = (
        await session.execute(select(Warehouse).where(or_(Warehouse.short_code == 'W2', Warehouse.name == 'Warehouse 2')))
    ).scalar_one_or_none()
    if secondary_warehouse is None:
        secondary_warehouse = Warehouse(
            short_code='W2',
            name='Warehouse 2',
            description='Overflow warehouse for internal transfers and backup stock.',
            address='8 Logistics Avenue, Chennai',
        )
        session.add(secondary_warehouse)
        await session.flush()
    else:
        secondary_warehouse.short_code = 'W2'
        secondary_warehouse.name = 'Warehouse 2'
        secondary_warehouse.description = 'Overflow warehouse for internal transfers and backup stock.'
        secondary_warehouse.address = '8 Logistics Avenue, Chennai'

    async def ensure_location(warehouse: Warehouse, short_code: str, name: str, location_type: LocationType, description: str) -> Location:
        location = await _one_by(session, Location, warehouse_id=warehouse.id, short_code=short_code)
        if location is None:
            location = Location(
                warehouse_id=warehouse.id,
                short_code=short_code,
                name=name,
                location_type=location_type,
                description=description,
                is_active=True,
            )
            session.add(location)
            await session.flush()
        else:
            location.name = name
            location.location_type = location_type
            location.description = description
            location.is_active = True
        return location

    receiving_location = await ensure_location(main_warehouse, 'RCV', 'Receiving Dock', LocationType.STAGING, 'Inbound receiving and inspection area.')
    picking_location = await ensure_location(main_warehouse, 'PKA', 'Rack A', LocationType.RACK, 'Primary picking rack for dispatch operations.')
    production_location = await ensure_location(main_warehouse, 'PROD', 'Production Floor', LocationType.FLOOR, 'Internal consumption floor for transferred stock.')
    secondary_location = await ensure_location(secondary_warehouse, 'B1', 'Bin 1', LocationType.BIN, 'Secondary warehouse storage bin.')

    supplier = await _one_by(session, Contact, name='Metro Steel Supplies')
    if supplier is None:
        supplier = Contact(
            name='Metro Steel Supplies',
            contact_type=ContactType.SUPPLIER,
            email='supply@metrosteel.com',
            phone='+91-9000001001',
            address='91 Vendor Road, Chennai',
        )
        session.add(supplier)
        await session.flush()
    else:
        supplier.contact_type = ContactType.SUPPLIER
        supplier.email = 'supply@metrosteel.com'
        supplier.phone = '+91-9000001001'
        supplier.address = '91 Vendor Road, Chennai'

    customer = await _one_by(session, Contact, name='Bright Retail India')
    if customer is None:
        customer = Contact(
            name='Bright Retail India',
            contact_type=ContactType.CUSTOMER,
            email='ops@brightretail.com',
            phone='+91-9000002002',
            address='44 Commerce Street, Bengaluru',
        )
        session.add(customer)
        await session.flush()
    else:
        customer.contact_type = ContactType.CUSTOMER
        customer.email = 'ops@brightretail.com'
        customer.phone = '+91-9000002002'
        customer.address = '44 Commerce Street, Bengaluru'

    async def ensure_product(
        *,
        sku: str,
        name: str,
        category_id,
        description: str,
        reorder_threshold: Decimal,
        standard_cost: Decimal,
        barcode: str,
    ) -> Product:
        product = await _one_by(session, Product, sku=sku)
        if product is None:
            product = Product(
                sku=sku,
                name=name,
                category_id=category_id,
                unit_of_measure='pcs',
                description=description,
                initial_stock=Decimal('0'),
                reorder_threshold=reorder_threshold,
                standard_cost=standard_cost,
                barcode=barcode,
                is_active=True,
            )
            session.add(product)
            await session.flush()
        else:
            product.name = name
            product.category_id = category_id
            product.unit_of_measure = 'pcs'
            product.description = description
            product.initial_stock = Decimal('0')
            product.reorder_threshold = reorder_threshold
            product.standard_cost = standard_cost
            product.barcode = barcode
            product.is_active = True
        return product

    steel_product = await ensure_product(
        sku='STEEL-001',
        name='Steel Sheet',
        category_id=raw_category.id,
        description='Demo stock item used for receipts, transfers, and adjustments.',
        reorder_threshold=Decimal('15'),
        standard_cost=Decimal('250'),
        barcode='890100100001',
    )
    box_product = await ensure_product(
        sku='BOX-001',
        name='Packing Box',
        category_id=pkg_category.id,
        description='Demo stock item used for outbound deliveries and transfer planning.',
        reorder_threshold=Decimal('20'),
        standard_cost=Decimal('45'),
        barcode='890100100002',
    )
    gloves_product = await ensure_product(
        sku='GLOVE-001',
        name='Safety Gloves',
        category_id=ppe_category.id,
        description='Low-stock demo product so the dashboard can show reorder pressure.',
        reorder_threshold=Decimal('12'),
        standard_cost=Decimal('30'),
        barcode='890100100003',
    )
    labels_product = await ensure_product(
        sku='LABEL-001',
        name='Barcode Label Roll',
        category_id=pkg_category.id,
        description='Out-of-stock demo product with pending inbound documents.',
        reorder_threshold=Decimal('10'),
        standard_cost=Decimal('18'),
        barcode='890100100004',
    )

    dashboard_module = await _ensure_module(session, 'Dashboard', 'DB', '/dashboard', 1)
    products_module = await _ensure_module(session, 'Products', 'PR', '/products', 2)
    operations_module = await _ensure_module(session, 'Operations', 'OP', '/operations', 3)
    admin_module = await _ensure_module(session, 'Admin', 'AD', '/admin', 4)
    profile_module = await _ensure_module(session, 'Profile', 'ME', '/profile', 5)

    dashboard_page = await _ensure_page(session, dashboard_module, 'Dashboard', '/dashboard', 'DashboardPageComponent', 1)
    products_page = await _ensure_page(session, products_module, 'Products', '/products', 'ProductsPageComponent', 1)
    receipts_page = await _ensure_page(session, operations_module, 'Receipts', '/operations/receipts', 'ReceiptsPageComponent', 1)
    deliveries_page = await _ensure_page(session, operations_module, 'Deliveries', '/operations/deliveries', 'DeliveriesPageComponent', 2)
    transfers_page = await _ensure_page(session, operations_module, 'Transfers', '/operations/transfers', 'TransfersPageComponent', 3)
    adjustments_page = await _ensure_page(session, operations_module, 'Adjustments', '/operations/adjustments', 'AdjustmentsPageComponent', 4)
    ledger_page = await _ensure_page(session, operations_module, 'Move History', '/operations/move-history', 'MoveHistoryPageComponent', 5)
    users_page = await _ensure_page(session, admin_module, 'Users', '/admin/users', 'AdminUsersPageComponent', 1)
    roles_page = await _ensure_page(session, admin_module, 'Roles', '/admin/roles', 'AdminRolesPageComponent', 2)
    permissions_page = await _ensure_page(session, admin_module, 'Permissions', '/admin/permissions', 'AdminPermissionsPageComponent', 3)
    audit_page = await _ensure_page(session, admin_module, 'Audit Logs', '/admin/audit-logs', 'AdminAuditLogsPageComponent', 4)
    await _ensure_page(session, profile_module, 'My Profile', '/profile', 'ProfilePageComponent', 1)

    permissions: dict[str, Permission] = {}
    permission_specs = [
        ('VIEW_DASHBOARD', 'View dashboard KPIs and recent stock moves.', dashboard_module, dashboard_page, PermissionAction.VIEW),
        ('VIEW_PRODUCTS', 'View and maintain product catalog items.', products_module, products_page, PermissionAction.VIEW),
        ('VIEW_RECEIPTS', 'View receipt documents.', operations_module, receipts_page, PermissionAction.VIEW),
        ('VIEW_DELIVERIES', 'View delivery orders.', operations_module, deliveries_page, PermissionAction.VIEW),
        ('VIEW_TRANSFERS', 'View internal transfers.', operations_module, transfers_page, PermissionAction.VIEW),
        ('VIEW_ADJUSTMENTS', 'View inventory adjustments.', operations_module, adjustments_page, PermissionAction.VIEW),
        ('VIEW_STOCK_LEDGER', 'View stock ledger and move history.', operations_module, ledger_page, PermissionAction.VIEW),
        ('VIEW_USERS', 'View users in admin panel.', admin_module, users_page, PermissionAction.VIEW),
        ('MANAGE_USERS', 'Create and update users in admin panel.', admin_module, users_page, PermissionAction.MANAGE),
        ('VIEW_ROLES', 'View roles in admin panel.', admin_module, roles_page, PermissionAction.VIEW),
        ('MANAGE_ROLES', 'Create and update roles in admin panel.', admin_module, roles_page, PermissionAction.MANAGE),
        ('VIEW_PERMISSIONS', 'View permissions in admin panel.', admin_module, permissions_page, PermissionAction.VIEW),
        ('MANAGE_PERMISSIONS', 'Create and update permissions in admin panel.', admin_module, permissions_page, PermissionAction.MANAGE),
        ('VIEW_AUDIT_LOGS', 'View audit logs in admin panel.', admin_module, audit_page, PermissionAction.VIEW),
        ('MANAGE_ADMIN', 'Full administrative management access.', admin_module, None, PermissionAction.MANAGE),
    ]
    for code, description, module, page, action in permission_specs:
        permissions[code] = await _ensure_permission(session, code, description, module, page, action)

    async def ensure_role(role_name: str, description: str) -> Role:
        role = await _one_by(session, Role, role_name=role_name)
        if role is None:
            role = Role(role_name=role_name, description=description, is_active=True)
            session.add(role)
            await session.flush()
        else:
            role.description = description
            role.is_active = True
        return role

    super_admin_role = await ensure_role('SUPER_ADMIN', 'Full administrative access across the platform.')
    inventory_manager_role = await ensure_role('INVENTORY_MANAGER', 'Inventory oversight across dashboard, products, and stock movements.')
    warehouse_staff_role = await ensure_role('WAREHOUSE_STAFF', 'Warehouse execution access for receipts, deliveries, transfers, and adjustments.')
    audit_reviewer_role = await ensure_role('AUDIT_REVIEWER', 'Read-only visibility into dashboards, stock ledger, and audit history.')

    await _ensure_role_permissions(session, super_admin_role, list(permissions.values()))
    await _ensure_role_permissions(
        session,
        inventory_manager_role,
        [
            permissions['VIEW_DASHBOARD'],
            permissions['VIEW_PRODUCTS'],
            permissions['VIEW_RECEIPTS'],
            permissions['VIEW_DELIVERIES'],
            permissions['VIEW_TRANSFERS'],
            permissions['VIEW_ADJUSTMENTS'],
            permissions['VIEW_STOCK_LEDGER'],
        ],
    )
    await _ensure_role_permissions(
        session,
        warehouse_staff_role,
        [
            permissions['VIEW_RECEIPTS'],
            permissions['VIEW_DELIVERIES'],
            permissions['VIEW_TRANSFERS'],
            permissions['VIEW_ADJUSTMENTS'],
            permissions['VIEW_STOCK_LEDGER'],
        ],
    )
    await _ensure_role_permissions(
        session,
        audit_reviewer_role,
        [permissions['VIEW_DASHBOARD'], permissions['VIEW_STOCK_LEDGER'], permissions['VIEW_AUDIT_LOGS']],
    )

    admin_user = await _ensure_user(
        session,
        login_id='admin001',
        first_name='System',
        last_name='Admin',
        email='admin@invicsux-demo.com',
        phone='+91-9000003003',
        password='Admin@123!',
        is_superuser=True,
    )
    manager_user = await _ensure_user(
        session,
        login_id='manager01',
        first_name='Inventory',
        last_name='Manager',
        email='manager@invicsux-demo.com',
        phone='+91-9000004004',
        password='Manager@123!',
        is_superuser=False,
    )
    staff_user = await _ensure_user(
        session,
        login_id='staff001',
        first_name='Warehouse',
        last_name='Staff',
        email='staff@invicsux-demo.com',
        phone='+91-9000005005',
        password='Staff@123!',
        is_superuser=False,
    )
    auditor_user = await _ensure_user(
        session,
        login_id='auditor01',
        first_name='Audit',
        last_name='Reviewer',
        email='auditor@invicsux-demo.com',
        phone='+91-9000006006',
        password='Audit@123!',
        is_superuser=False,
    )
    warehouse_two_user = await _ensure_user(
        session,
        login_id='w2staff01',
        first_name='Warehouse',
        last_name='Two',
        email='w2staff@invicsux-demo.com',
        phone='+91-9000007007',
        password='Warehouse2@123!',
        is_superuser=False,
    )

    await _ensure_user_roles(session, admin_user, [super_admin_role])
    await _ensure_user_roles(session, manager_user, [inventory_manager_role, warehouse_staff_role])
    await _ensure_user_roles(session, staff_user, [warehouse_staff_role])
    await _ensure_user_roles(session, auditor_user, [audit_reviewer_role])
    await _ensure_user_roles(session, warehouse_two_user, [warehouse_staff_role])

    await _ensure_user_warehouses(session, admin_user, [main_warehouse, secondary_warehouse], main_warehouse)
    await _ensure_user_warehouses(session, manager_user, [main_warehouse, secondary_warehouse], main_warehouse)
    await _ensure_user_warehouses(session, staff_user, [main_warehouse], main_warehouse)
    await _ensure_user_warehouses(session, auditor_user, [main_warehouse, secondary_warehouse], main_warehouse)
    await _ensure_user_warehouses(session, warehouse_two_user, [secondary_warehouse], secondary_warehouse)

    await session.commit()
    return DemoContext(
        admin_user=admin_user,
        main_warehouse=main_warehouse,
        secondary_warehouse=secondary_warehouse,
        receiving_location=receiving_location,
        picking_location=picking_location,
        production_location=production_location,
        secondary_location=secondary_location,
        steel_product=steel_product,
        box_product=box_product,
        gloves_product=gloves_product,
        labels_product=labels_product,
        supplier=supplier,
        customer=customer,
    )


async def _document_exists(session: AsyncSession, model: type, label: str) -> bool:
    note = _seed_note(label)
    return (await session.execute(select(model.id).where(model.notes == note))).scalars().first() is not None


async def _seed_documents(session: AsyncSession, context: DemoContext) -> None:
    receipt_service = ReceiptService(session, context.admin_user)
    delivery_service = DeliveryOrderService(session, context.admin_user)
    transfer_service = InternalTransferService(session, context.admin_user)
    adjustment_service = InventoryAdjustmentService(session, context.admin_user)
    today = date.today()

    if not await _document_exists(session, Receipt, 'receipt-done-main-inbound'):
        done_receipt = await receipt_service.create_document(
            ReceiptUpsertRequest(
                supplier_id=context.supplier.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today - timedelta(days=5),
                notes=_seed_note('receipt-done-main-inbound'),
                responsible_user_id=context.admin_user.id,
                lines=[
                    {'product_id': context.steel_product.id, 'quantity_received': Decimal('120'), 'unit_cost': Decimal('250')},
                    {'product_id': context.box_product.id, 'quantity_received': Decimal('60'), 'unit_cost': Decimal('45')},
                ],
            )
        )
        await receipt_service.mark_ready(done_receipt.id)
        await receipt_service.validate(done_receipt.id)

    if not await _document_exists(session, Receipt, 'receipt-done-gloves-inbound'):
        low_stock_receipt = await receipt_service.create_document(
            ReceiptUpsertRequest(
                supplier_id=context.supplier.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today - timedelta(days=4),
                notes=_seed_note('receipt-done-gloves-inbound'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.gloves_product.id, 'quantity_received': Decimal('15'), 'unit_cost': Decimal('30')}],
            )
        )
        await receipt_service.mark_ready(low_stock_receipt.id)
        await receipt_service.validate(low_stock_receipt.id)

    if not await _document_exists(session, Receipt, 'receipt-draft-labels'):
        await receipt_service.create_document(
            ReceiptUpsertRequest(
                supplier_id=context.supplier.id,
                warehouse_id=context.secondary_warehouse.id,
                location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=1),
                notes=_seed_note('receipt-draft-labels'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.labels_product.id, 'quantity_received': Decimal('40'), 'unit_cost': Decimal('18')}],
            )
        )

    if not await _document_exists(session, Receipt, 'receipt-ready-boxes-secondary'):
        ready_receipt = await receipt_service.create_document(
            ReceiptUpsertRequest(
                supplier_id=context.supplier.id,
                warehouse_id=context.secondary_warehouse.id,
                location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=2),
                notes=_seed_note('receipt-ready-boxes-secondary'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'quantity_received': Decimal('25'), 'unit_cost': Decimal('47')}],
            )
        )
        await receipt_service.mark_ready(ready_receipt.id)

    if not await _document_exists(session, Receipt, 'receipt-canceled-steel-secondary'):
        canceled_receipt = await receipt_service.create_document(
            ReceiptUpsertRequest(
                supplier_id=context.supplier.id,
                warehouse_id=context.secondary_warehouse.id,
                location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=4),
                notes=_seed_note('receipt-canceled-steel-secondary'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.steel_product.id, 'quantity_received': Decimal('18'), 'unit_cost': Decimal('252')}],
            )
        )
        await receipt_service.cancel(canceled_receipt.id)

    if not await _document_exists(session, DeliveryOrder, 'delivery-done-customer-shipment'):
        done_delivery = await delivery_service.create_document(
            DeliveryOrderUpsertRequest(
                contact_id=context.customer.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today - timedelta(days=3),
                delivery_address=context.customer.address,
                notes=_seed_note('delivery-done-customer-shipment'),
                responsible_user_id=context.admin_user.id,
                lines=[
                    {'product_id': context.steel_product.id, 'quantity': Decimal('20')},
                    {'product_id': context.box_product.id, 'quantity': Decimal('8')},
                ],
            )
        )
        await delivery_service.mark_ready(done_delivery.id)
        await delivery_service.validate(done_delivery.id)

    if not await _document_exists(session, DeliveryOrder, 'delivery-done-gloves-low-stock'):
        low_stock_delivery = await delivery_service.create_document(
            DeliveryOrderUpsertRequest(
                contact_id=context.customer.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today - timedelta(days=2),
                delivery_address=context.customer.address,
                notes=_seed_note('delivery-done-gloves-low-stock'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.gloves_product.id, 'quantity': Decimal('5')}],
            )
        )
        await delivery_service.mark_ready(low_stock_delivery.id)
        await delivery_service.validate(low_stock_delivery.id)

    if not await _document_exists(session, DeliveryOrder, 'delivery-waiting-shortage'):
        waiting_delivery = await delivery_service.create_document(
            DeliveryOrderUpsertRequest(
                contact_id=context.customer.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today + timedelta(days=2),
                delivery_address=context.customer.address,
                notes=_seed_note('delivery-waiting-shortage'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.steel_product.id, 'quantity': Decimal('500')}],
            )
        )
        await delivery_service.mark_ready(waiting_delivery.id)

    if not await _document_exists(session, DeliveryOrder, 'delivery-ready-boxes'):
        ready_delivery = await delivery_service.create_document(
            DeliveryOrderUpsertRequest(
                contact_id=context.customer.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.picking_location.id,
                scheduled_date=today + timedelta(days=3),
                delivery_address=context.customer.address,
                notes=_seed_note('delivery-ready-boxes'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'quantity': Decimal('6')}],
            )
        )
        await delivery_service.mark_ready(ready_delivery.id)

    if not await _document_exists(session, DeliveryOrder, 'delivery-canceled-boxes'):
        canceled_delivery = await delivery_service.create_document(
            DeliveryOrderUpsertRequest(
                contact_id=context.customer.id,
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today + timedelta(days=5),
                delivery_address=context.customer.address,
                notes=_seed_note('delivery-canceled-boxes'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'quantity': Decimal('3')}],
            )
        )
        await delivery_service.cancel(canceled_delivery.id)

    if not await _document_exists(session, InternalTransfer, 'transfer-done-production-replenishment'):
        done_transfer = await transfer_service.create_document(
            InternalTransferUpsertRequest(
                source_warehouse_id=context.main_warehouse.id,
                source_location_id=context.receiving_location.id,
                destination_warehouse_id=context.main_warehouse.id,
                destination_location_id=context.production_location.id,
                scheduled_date=today - timedelta(days=1),
                notes=_seed_note('transfer-done-production-replenishment'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.steel_product.id, 'quantity': Decimal('35')}],
            )
        )
        await transfer_service.mark_ready(done_transfer.id)
        await transfer_service.validate(done_transfer.id)

    if not await _document_exists(session, InternalTransfer, 'transfer-ready-secondary-restock'):
        ready_transfer = await transfer_service.create_document(
            InternalTransferUpsertRequest(
                source_warehouse_id=context.main_warehouse.id,
                source_location_id=context.receiving_location.id,
                destination_warehouse_id=context.secondary_warehouse.id,
                destination_location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=3),
                notes=_seed_note('transfer-ready-secondary-restock'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'quantity': Decimal('10')}],
            )
        )
        await transfer_service.mark_ready(ready_transfer.id)

    if not await _document_exists(session, InternalTransfer, 'transfer-waiting-shortage'):
        waiting_transfer = await transfer_service.create_document(
            InternalTransferUpsertRequest(
                source_warehouse_id=context.main_warehouse.id,
                source_location_id=context.receiving_location.id,
                destination_warehouse_id=context.secondary_warehouse.id,
                destination_location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=4),
                notes=_seed_note('transfer-waiting-shortage'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'quantity': Decimal('500')}],
            )
        )
        await transfer_service.mark_ready(waiting_transfer.id)

    if not await _document_exists(session, InternalTransfer, 'transfer-canceled-steel'):
        canceled_transfer = await transfer_service.create_document(
            InternalTransferUpsertRequest(
                source_warehouse_id=context.main_warehouse.id,
                source_location_id=context.receiving_location.id,
                destination_warehouse_id=context.secondary_warehouse.id,
                destination_location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=6),
                notes=_seed_note('transfer-canceled-steel'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.steel_product.id, 'quantity': Decimal('5')}],
            )
        )
        await transfer_service.cancel(canceled_transfer.id)

    if not await _document_exists(session, InventoryAdjustment, 'adjustment-done-production-count'):
        done_adjustment = await adjustment_service.create_document(
            InventoryAdjustmentUpsertRequest(
                warehouse_id=context.main_warehouse.id,
                location_id=context.production_location.id,
                scheduled_date=today,
                notes=_seed_note('adjustment-done-production-count'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.steel_product.id, 'counted_quantity': Decimal('33')}],
            )
        )
        await adjustment_service.mark_ready(done_adjustment.id)
        await adjustment_service.validate(done_adjustment.id)

    if not await _document_exists(session, InventoryAdjustment, 'adjustment-ready-secondary-boxes'):
        ready_adjustment = await adjustment_service.create_document(
            InventoryAdjustmentUpsertRequest(
                warehouse_id=context.secondary_warehouse.id,
                location_id=context.secondary_location.id,
                scheduled_date=today + timedelta(days=1),
                notes=_seed_note('adjustment-ready-secondary-boxes'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'counted_quantity': Decimal('20')}],
            )
        )
        await adjustment_service.mark_ready(ready_adjustment.id)

    if not await _document_exists(session, InventoryAdjustment, 'adjustment-draft-gloves'):
        await adjustment_service.create_document(
            InventoryAdjustmentUpsertRequest(
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today + timedelta(days=2),
                notes=_seed_note('adjustment-draft-gloves'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.gloves_product.id, 'counted_quantity': Decimal('9')}],
            )
        )

    if not await _document_exists(session, InventoryAdjustment, 'adjustment-canceled-boxes'):
        canceled_adjustment = await adjustment_service.create_document(
            InventoryAdjustmentUpsertRequest(
                warehouse_id=context.main_warehouse.id,
                location_id=context.receiving_location.id,
                scheduled_date=today + timedelta(days=4),
                notes=_seed_note('adjustment-canceled-boxes'),
                responsible_user_id=context.admin_user.id,
                lines=[{'product_id': context.box_product.id, 'counted_quantity': Decimal('50')}],
            )
        )
        await adjustment_service.cancel(canceled_adjustment.id)


async def seed_demo_data() -> dict[str, object]:
    async with AsyncSessionLocal() as session:
        context = await _ensure_reference_data(session)
        await _seed_documents(session, context)
        return {
            'seeded': True,
            'demo_users': [
                {'login_id': 'admin001', 'email': 'admin@invicsux-demo.com', 'password': 'Admin@123!', 'roles': ['SUPER_ADMIN']},
                {'login_id': 'manager01', 'email': 'manager@invicsux-demo.com', 'password': 'Manager@123!', 'roles': ['INVENTORY_MANAGER', 'WAREHOUSE_STAFF']},
                {'login_id': 'staff001', 'email': 'staff@invicsux-demo.com', 'password': 'Staff@123!', 'roles': ['WAREHOUSE_STAFF']},
                {'login_id': 'auditor01', 'email': 'auditor@invicsux-demo.com', 'password': 'Audit@123!', 'roles': ['AUDIT_REVIEWER']},
                {'login_id': 'w2staff01', 'email': 'w2staff@invicsux-demo.com', 'password': 'Warehouse2@123!', 'roles': ['WAREHOUSE_STAFF']},
            ],
            'warehouses': ['Main Warehouse', 'Warehouse 2'],
            'products': ['Steel Sheet', 'Packing Box', 'Safety Gloves', 'Barcode Label Roll'],
            'seed_marker': SEED_NOTES_MARKER,
            'demo_flow': {
                'receipts': ['draft', 'ready', 'done', 'canceled'],
                'deliveries': ['waiting', 'ready', 'done', 'canceled'],
                'transfers': ['waiting', 'ready', 'done', 'canceled'],
                'adjustments': ['draft', 'ready', 'done', 'canceled'],
                'dashboard_examples': ['low_stock', 'out_of_stock', 'pending_documents', 'recent_ledger_moves'],
            },
        }


def main() -> None:
    print(json.dumps(asyncio.run(seed_demo_data()), indent=2))


if __name__ == '__main__':
    main()
