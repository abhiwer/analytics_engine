"""Initial schema migration

Revision ID: 001
Revises:
Create Date: 2026-02-04 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database schema."""

    # Historic Prices table
    op.create_table(
        'historic_prices',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('open', sa.Numeric(15, 2), nullable=False),
        sa.Column('high', sa.Numeric(15, 2), nullable=False),
        sa.Column('low', sa.Numeric(15, 2), nullable=False),
        sa.Column('close', sa.Numeric(15, 2), nullable=False),
        sa.Column('volume', sa.Integer(), nullable=True),
        sa.Column('adj_close', sa.Numeric(15, 2), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('symbol', 'date', name='uq_symbol_date')
    )
    op.create_index('idx_symbol_date', 'historic_prices', ['symbol', 'date'])
    op.create_index('idx_symbol', 'historic_prices', ['symbol'])

    # Historic Metadata table
    op.create_table(
        'historic_metadata',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('last_updated', sa.DateTime(), nullable=True),
        sa.Column('data_points_count', sa.Integer(), nullable=True),
        sa.Column('first_date', sa.DateTime(), nullable=True),
        sa.Column('last_date', sa.DateTime(), nullable=True),
        sa.Column('source', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('symbol')
    )
    op.create_index(op.f('ix_historic_metadata_symbol'), 'historic_metadata', ['symbol'])

    # Live Prices table
    op.create_table(
        'live_prices',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('price', sa.Numeric(15, 2), nullable=False),
        sa.Column('bid', sa.Numeric(15, 2), nullable=True),
        sa.Column('ask', sa.Numeric(15, 2), nullable=True),
        sa.Column('volume', sa.Integer(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('change', sa.Numeric(15, 2), nullable=True),
        sa.Column('change_percent', sa.Numeric(10, 4), nullable=True),
        sa.Column('market_cap', sa.Numeric(20, 2), nullable=True),
        sa.Column('pe_ratio', sa.Numeric(10, 2), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('symbol')
    )
    op.create_index(op.f('ix_live_prices_symbol'), 'live_prices', ['symbol'])
    op.create_index(op.f('ix_live_prices_timestamp'), 'live_prices', ['timestamp'])

    # Live Snapshots table
    op.create_table(
        'live_snapshots',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('price', sa.Numeric(15, 2), nullable=False),
        sa.Column('open', sa.Numeric(15, 2), nullable=True),
        sa.Column('high', sa.Numeric(15, 2), nullable=True),
        sa.Column('low', sa.Numeric(15, 2), nullable=True),
        sa.Column('volume', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_symbol_timestamp', 'live_snapshots', ['symbol', 'timestamp'])
    op.create_index(op.f('ix_live_snapshots_symbol'), 'live_snapshots', ['symbol'])
    op.create_index(op.f('ix_live_snapshots_timestamp'), 'live_snapshots', ['timestamp'])

    # Live Errors table
    op.create_table(
        'live_errors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('error_type', sa.String(50), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_live_errors_symbol'), 'live_errors', ['symbol'])
    op.create_index(op.f('ix_live_errors_timestamp'), 'live_errors', ['timestamp'])

    # Sectors table
    op.create_table(
        'sectors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('color_code', sa.String(7), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )

    # Industries table
    op.create_table(
        'industries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('sector_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['sector_id'], ['sectors.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('sector_id', 'name', name='uq_sector_industry')
    )
    op.create_index(op.f('ix_industries_sector_id'), 'industries', ['sector_id'])

    # News Articles table
    op.create_table(
        'news_articles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('url', sa.String(500), nullable=False),
        sa.Column('source', sa.String(100), nullable=False),
        sa.Column('published_at', sa.DateTime(), nullable=False),
        sa.Column('fetched_at', sa.DateTime(), nullable=True),
        sa.Column('author', sa.String(200), nullable=True),
        sa.Column('image_url', sa.String(500), nullable=True),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('category', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('url'),
        sa.UniqueConstraint('content_hash')
    )
    op.create_index('idx_source_date', 'news_articles', ['source', 'published_at'])
    op.create_index(op.f('ix_news_articles_category'), 'news_articles', ['category'])
    op.create_index(op.f('ix_news_articles_content_hash'), 'news_articles', ['content_hash'])
    op.create_index(op.f('ix_news_articles_published_at'), 'news_articles', ['published_at'])
    op.create_index(op.f('ix_news_articles_source'), 'news_articles', ['source'])

    # Symbol Sector Mappings table
    op.create_table(
        'symbol_sector_mappings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('sector_id', sa.Integer(), nullable=False),
        sa.Column('industry_id', sa.Integer(), nullable=True),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('confidence', sa.Numeric(3, 2), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['industry_id'], ['industries.id']),
        sa.ForeignKeyConstraint(['sector_id'], ['sectors.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('symbol', 'sector_id', name='uq_symbol_sector')
    )
    op.create_index('idx_symbol_sector_mapping', 'symbol_sector_mappings', ['symbol'])
    op.create_index(op.f('ix_symbol_sector_mappings_industry_id'), 'symbol_sector_mappings', ['industry_id'])
    op.create_index(op.f('ix_symbol_sector_mappings_sector_id'), 'symbol_sector_mappings', ['sector_id'])
    op.create_index(op.f('ix_symbol_sector_mappings_symbol'), 'symbol_sector_mappings', ['symbol'])

    # News Symbol Mappings table
    op.create_table(
        'news_symbol_mappings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('relevance_score', sa.Numeric(3, 2), nullable=False),
        sa.Column('extraction_method', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['article_id'], ['news_articles.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('article_id', 'symbol', name='uq_article_symbol')
    )
    op.create_index('idx_news_symbol_mapping_symbol', 'news_symbol_mappings', ['symbol'])
    op.create_index(op.f('ix_news_symbol_mappings_article_id'), 'news_symbol_mappings', ['article_id'])
    op.create_index(op.f('ix_news_symbol_mappings_symbol'), 'news_symbol_mappings', ['symbol'])

    # News Sector Mappings table
    op.create_table(
        'news_sector_mappings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('sector_id', sa.Integer(), nullable=False),
        sa.Column('relevance_score', sa.Numeric(3, 2), nullable=False),
        sa.Column('extraction_method', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['article_id'], ['news_articles.id']),
        sa.ForeignKeyConstraint(['sector_id'], ['sectors.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('article_id', 'sector_id', name='uq_article_sector')
    )
    op.create_index('idx_sector', 'news_sector_mappings', ['sector_id'])
    op.create_index(op.f('ix_news_sector_mappings_article_id'), 'news_sector_mappings', ['article_id'])
    op.create_index(op.f('ix_news_sector_mappings_sector_id'), 'news_sector_mappings', ['sector_id'])

    # News Updates table
    op.create_table(
        'news_updates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('articles_fetched', sa.Integer(), nullable=True),
        sa.Column('articles_new', sa.Integer(), nullable=True),
        sa.Column('articles_updated', sa.Integer(), nullable=True),
        sa.Column('articles_duplicates', sa.Integer(), nullable=True),
        sa.Column('errors', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_news_updates_timestamp'), 'news_updates', ['timestamp'])


def downgrade() -> None:
    """Drop all tables."""
    op.drop_table('news_updates')
    op.drop_table('news_sector_mappings')
    op.drop_table('news_symbol_mappings')
    op.drop_table('symbol_sector_mappings')
    op.drop_table('news_articles')
    op.drop_table('industries')
    op.drop_table('sectors')
    op.drop_table('live_errors')
    op.drop_table('live_snapshots')
    op.drop_table('live_prices')
    op.drop_table('historic_metadata')
    op.drop_table('historic_prices')
