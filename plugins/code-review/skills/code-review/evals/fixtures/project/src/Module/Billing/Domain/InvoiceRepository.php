<?php

declare(strict_types=1);

namespace App\Module\Billing\Domain;

interface InvoiceRepository
{
    public function save(Invoice $invoice): void;

    public function existsForOrder(string $orderId): bool;
}
