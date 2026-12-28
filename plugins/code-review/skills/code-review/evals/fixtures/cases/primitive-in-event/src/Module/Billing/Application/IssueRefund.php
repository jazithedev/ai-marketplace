<?php

declare(strict_types=1);

namespace App\Module\Billing\Application;

use App\Module\Shared\Domain\Money;

final readonly class IssueRefund
{
    public function __construct(
        public string $orderId,
        public Money $amount,
    ) {
    }
}
