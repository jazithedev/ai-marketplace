<?php

declare(strict_types=1);

namespace App\Module\Billing\Application;

use App\Module\Billing\Domain\Invoice;
use App\Module\Billing\Domain\InvoiceRepository;

final readonly class IssueInvoiceHandler
{
    public function __construct(private InvoiceRepository $invoices)
    {
    }

    public function __invoke(IssueInvoice $command): void
    {
        if ($this->invoices->existsForOrder($command->orderId)) {
            return;
        }

        $this->invoices->save(new Invoice($command->orderId, $command->total));
    }
}
