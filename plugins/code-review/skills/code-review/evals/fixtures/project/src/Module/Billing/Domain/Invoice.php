<?php

declare(strict_types=1);

namespace App\Module\Billing\Domain;

use App\Module\Shared\Domain\Money;

final readonly class Invoice
{
    public function __construct(
        public string $orderId,
        public Money $total,
    ) {
    }
}
