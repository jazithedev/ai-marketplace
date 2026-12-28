<?php

declare(strict_types=1);

namespace App\Tests\Fake;

use App\Module\Billing\Domain\Invoice;
use App\Module\Billing\Domain\InvoiceRepository;
use Override;

final class InMemoryInvoiceRepository implements InvoiceRepository
{
    /** @var array<string, Invoice> */
    private array $invoices = [];

    #[Override]
    public function save(Invoice $invoice): void
    {
        $this->invoices[$invoice->orderId] = $invoice;
    }

    #[Override]
    public function existsForOrder(string $orderId): bool
    {
        return isset($this->invoices[$orderId]);
    }
}
