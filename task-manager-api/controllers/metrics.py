def completion_rate(completed, total):
    """Percentual concluído, com duas casas; 0 quando não há itens."""
    return round((completed / total) * 100, 2) if total > 0 else 0
