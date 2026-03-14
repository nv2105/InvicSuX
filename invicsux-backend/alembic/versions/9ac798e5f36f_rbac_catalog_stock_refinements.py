"""rbac_catalog_stock_refinements

Revision ID: 9ac798e5f36f
Revises: 1bcad4f7a222
Create Date: 2026-03-14 14:23:06.120591
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = '9ac798e5f36f'
down_revision = '1bcad4f7a222'
branch_labels = None
depends_on = None


location_type_enum = postgresql.ENUM('ZONE', 'ROOM', 'RACK', 'BIN', 'STAGING', 'FLOOR', name='location_type')
permission_action_enum = postgresql.ENUM(
    'VIEW', 'CREATE', 'UPDATE', 'DELETE', 'VALIDATE', 'CANCEL', 'PRINT', 'MANAGE', name='permission_action'
)


def upgrade() -> None:
    bind = op.get_bind()
    location_type_enum.create(bind, checkfirst=True)
    permission_action_enum.create(bind, checkfirst=True)

    op.add_column('locations', sa.Column('location_type', location_type_enum, server_default='ZONE', nullable=False))
    op.create_index(op.f('ix_locations_location_type'), 'locations', ['location_type'], unique=False)
    op.create_index('ix_locations_type_active', 'locations', ['location_type', 'is_active'], unique=False)

    op.create_index('ix_modules_display_order', 'modules', ['display_order'], unique=False)
    op.create_index('ix_pages_module_display_order', 'pages', ['module_id', 'display_order'], unique=False)

    op.add_column('permissions', sa.Column('action', permission_action_enum, server_default='VIEW', nullable=False))
    op.add_column('permissions', sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False))
    op.create_index(op.f('ix_permissions_action'), 'permissions', ['action'], unique=False)
    op.create_index('ix_permissions_action_active', 'permissions', ['action', 'is_active'], unique=False)
    op.create_unique_constraint('uq_permissions_module_page_action', 'permissions', ['module_id', 'page_id', 'action'])

    op.add_column('product_categories', sa.Column('code', sa.String(length=40), nullable=True))
    op.create_unique_constraint('uq_product_categories_code', 'product_categories', ['code'])

    op.add_column('products', sa.Column('barcode', sa.String(length=120), nullable=True))
    op.add_column('products', sa.Column('standard_cost', sa.Numeric(precision=14, scale=2), server_default='0', nullable=False))
    op.create_unique_constraint('uq_products_barcode', 'products', ['barcode'])

    op.add_column('roles', sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False))

    op.add_column('stock_ledger', sa.Column('movement_group_id', sa.Uuid(), nullable=False))
    op.add_column('stock_ledger', sa.Column('unit_cost', sa.Numeric(precision=14, scale=2), nullable=True))
    op.add_column('stock_ledger', sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index('ix_stock_ledger_movement_group_id', 'stock_ledger', ['movement_group_id'], unique=False)
    op.create_check_constraint('ck_stock_ledger_quantity_delta_non_zero', 'stock_ledger', 'quantity_delta <> 0')
    op.create_check_constraint('ck_stock_ledger_balance_after_non_negative', 'stock_ledger', 'balance_after >= 0')

    op.add_column('user_warehouses', sa.Column('is_default', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('warehouses', sa.Column('description', sa.Text(), nullable=True))

    op.create_check_constraint('ck_stock_balances_on_hand_non_negative', 'stock_balances', 'on_hand_quantity >= 0')
    op.create_check_constraint('ck_stock_balances_reserved_non_negative', 'stock_balances', 'reserved_quantity >= 0')
    op.create_check_constraint('ck_stock_balances_reserved_lte_on_hand', 'stock_balances', 'reserved_quantity <= on_hand_quantity')

    op.create_check_constraint('ck_receipt_lines_quantity_received_positive', 'receipt_lines', 'quantity_received > 0')
    op.create_check_constraint('ck_receipt_lines_unit_cost_non_negative', 'receipt_lines', 'unit_cost IS NULL OR unit_cost >= 0')
    op.create_check_constraint('ck_delivery_lines_quantity_positive', 'delivery_lines', 'quantity > 0')
    op.create_check_constraint('ck_internal_transfer_lines_quantity_positive', 'internal_transfer_lines', 'quantity > 0')
    op.create_check_constraint(
        'ck_inventory_adjustment_lines_counted_quantity_non_negative',
        'inventory_adjustment_lines',
        'counted_quantity >= 0',
    )


def downgrade() -> None:
    op.drop_constraint('ck_inventory_adjustment_lines_counted_quantity_non_negative', 'inventory_adjustment_lines', type_='check')
    op.drop_constraint('ck_internal_transfer_lines_quantity_positive', 'internal_transfer_lines', type_='check')
    op.drop_constraint('ck_delivery_lines_quantity_positive', 'delivery_lines', type_='check')
    op.drop_constraint('ck_receipt_lines_unit_cost_non_negative', 'receipt_lines', type_='check')
    op.drop_constraint('ck_receipt_lines_quantity_received_positive', 'receipt_lines', type_='check')

    op.drop_constraint('ck_stock_balances_reserved_lte_on_hand', 'stock_balances', type_='check')
    op.drop_constraint('ck_stock_balances_reserved_non_negative', 'stock_balances', type_='check')
    op.drop_constraint('ck_stock_balances_on_hand_non_negative', 'stock_balances', type_='check')

    op.drop_column('warehouses', 'description')
    op.drop_column('user_warehouses', 'is_default')

    op.drop_constraint('ck_stock_ledger_balance_after_non_negative', 'stock_ledger', type_='check')
    op.drop_constraint('ck_stock_ledger_quantity_delta_non_zero', 'stock_ledger', type_='check')
    op.drop_index('ix_stock_ledger_movement_group_id', table_name='stock_ledger')
    op.drop_column('stock_ledger', 'occurred_at')
    op.drop_column('stock_ledger', 'unit_cost')
    op.drop_column('stock_ledger', 'movement_group_id')

    op.drop_column('roles', 'is_active')

    op.drop_constraint('uq_products_barcode', 'products', type_='unique')
    op.drop_column('products', 'standard_cost')
    op.drop_column('products', 'barcode')

    op.drop_constraint('uq_product_categories_code', 'product_categories', type_='unique')
    op.drop_column('product_categories', 'code')

    op.drop_constraint('uq_permissions_module_page_action', 'permissions', type_='unique')
    op.drop_index('ix_permissions_action_active', table_name='permissions')
    op.drop_index(op.f('ix_permissions_action'), table_name='permissions')
    op.drop_column('permissions', 'is_active')
    op.drop_column('permissions', 'action')

    op.drop_index('ix_pages_module_display_order', table_name='pages')
    op.drop_index('ix_modules_display_order', table_name='modules')

    op.drop_index('ix_locations_type_active', table_name='locations')
    op.drop_index(op.f('ix_locations_location_type'), table_name='locations')
    op.drop_column('locations', 'location_type')

    permission_action_enum.drop(op.get_bind(), checkfirst=True)
    location_type_enum.drop(op.get_bind(), checkfirst=True)
