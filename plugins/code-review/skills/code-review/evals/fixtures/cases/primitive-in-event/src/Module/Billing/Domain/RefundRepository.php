<?php

declare(strict_types=1);

namespace App\Module\Billing\Domain;

interface RefundRepository
{
    public function save(Refund $refund): void;
}
