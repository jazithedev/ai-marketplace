<?php

declare(strict_types=1);

namespace App\Module\Billing\Domain;

use App\Module\Shared\Domain\Money;

final readonly class Refund
{
    public function __construct(
        public string $orderId,
        public Money $amount,
    ) {
    }
}
